"""Day 1 demo: the troll at the bridge.

Run it from this day's folder. It doesn't need .env:
    uv run demos/troll_bridge.py

The troll's node stops the graph to ask you for the password, and waits.
The graph carries on when your answer arrives. The numbered comments
match the lesson.
"""

from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

PASSWORD = 'mellow'


class BridgeState(TypedDict):
    password: str
    outcome: str


def ask_password(state: BridgeState) -> dict:
    print('  (the troll clears its throat)')
    # 1. interrupt() stops the graph here, and hands the question to the caller.
    # 4. When the run carries on, interrupt() returns the answer.
    password = interrupt('Halt! What is the password?')
    print(f'  (the troll hears {password!r})')
    return {'password': password}


def cross(state: BridgeState) -> dict:
    if state['password'] == PASSWORD:
        return {'outcome': 'The troll steps aside. You cross the bridge.'}
    return {'outcome': 'The troll shakes its head. You go back the way you came.'}


def build_graph(checkpointer: BaseCheckpointSaver | None = None) -> CompiledStateGraph:
    builder = StateGraph(BridgeState)
    builder.add_node(ask_password)
    builder.add_node(cross)
    builder.add_edge(START, 'ask_password')
    builder.add_edge('ask_password', 'cross')
    builder.add_edge('cross', END)
    # 2. A graph that pauses needs a checkpointer, to save where it stopped.
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'tam'}}

    # 1. The run stops at the interrupt. The question is in '__interrupt__'.
    print('First invoke:')
    result = graph.invoke({'password': '', 'outcome': ''}, config)
    print('The troll asks:', result['__interrupt__'][0].value)

    # 3. The pause is saved. get_state() shows the node that's waiting.
    snapshot = graph.get_state(config)
    print('Waiting at:    ', snapshot.next)
    print('The question:  ', snapshot.interrupts[0].value)

    # 4. Command(resume=...) carries on, and the answer comes out of interrupt().
    # 5. The node runs again from the top, so the throat is cleared twice.
    print('\nResuming:')
    result = graph.invoke(Command(resume='mellow'), config)
    print(result['outcome'])

    # 2. Without a checkpointer, there is nothing to resume.
    try:
        forgetful = build_graph()
        forgetful.invoke({'password': '', 'outcome': ''})
        forgetful.invoke(Command(resume='mellow'))
    except RuntimeError as error:
        print('\nNo checkpointer:', error)
