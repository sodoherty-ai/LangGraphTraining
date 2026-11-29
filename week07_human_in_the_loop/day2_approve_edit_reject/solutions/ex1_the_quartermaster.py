"""Day 2, exercise 1: the quartermaster. (Reference solution)

Soldiers ask the quartermaster for supplies. Nothing leaves the store
until the captain approves the request, or turns it down.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import Literal, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt


class SupplyState(TypedDict):
    soldier: str
    request: str
    outcome: str


def review(state: SupplyState) -> Command[Literal['send_supplies', 'refuse']]:
    """Ask the captain with interrupt(), passing this dict:
        {'question': 'Approve this request?',
         'request': <the request>,
         'actions': ['approve', 'reject']}

    The answer is a dict with an 'action' key.
        'approve' -> Command(goto='send_supplies')
        'reject'  -> Command(goto='refuse'), also setting the outcome to
                     'Refused: <the answer's reason>'
    """
    decision = interrupt(
        {
            'question': 'Approve this request?',
            'request': state['request'],
            'actions': ['approve', 'reject'],
        }
    )
    if decision['action'] == 'approve':
        return Command(goto='send_supplies')

    return Command(update={'outcome': f'Refused: {decision['reason']}'}, goto='refuse')


def send_supplies(state: SupplyState) -> dict:
    """Done for you."""
    return {'outcome': f'Sent {state['request']} to {state['soldier']}.'}


def refuse(state: SupplyState) -> dict:
    """Done for you. The outcome was set by review."""
    return {}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> review, which chooses send_supplies or refuse,
    and both go to END."""
    builder = StateGraph(SupplyState)
    builder.add_node(review)
    builder.add_node(send_supplies)
    builder.add_node(refuse)
    builder.add_edge(START, 'review')
    builder.add_edge('send_supplies', END)
    builder.add_edge('refuse', END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    requests = {'ada': '20 arrows', 'bram': 'a barrel of ale'}
    for soldier, request in requests.items():
        config = {'configurable': {'thread_id': soldier}}
        result = graph.invoke({'soldier': soldier, 'request': request, 'outcome': ''}, config)
        print(f'{soldier} asks for {result['__interrupt__'][0].value['request']}.')
        if input('Approve? (y/n) ').strip().lower().startswith('y'):
            decision = {'action': 'approve'}
        else:
            decision = {'action': 'reject', 'reason': input('Why not? ').strip()}
        print(graph.invoke(Command(resume=decision), config)['outcome'])
