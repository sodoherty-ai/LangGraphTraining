"""Day 3, exercise 1: the ferryman. (Reference solution)

The ferryman won't take you until he's been offered a proper fare. He
keeps asking until the answer is a number, and at least three coins.
After three bad answers he gives up, and pushes off without you.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

FARE = 3
ASK = 'How many coins will you pay to cross?'
NOT_A_NUMBER = 'That is not a number. How many coins?'
TOO_FEW = 'Three coins at least. How many coins?'
MAX_ATTEMPTS = 3


class FerryState(TypedDict):
    paid: int


def ask_fare(state: FerryState) -> dict:
    """Ask with interrupt(ASK). Keep asking until the answer is a whole
    number of at least FARE coins, then return it as 'paid', as an int.

    If an answer isn't made of digits (answer.isdigit() is False), ask
    again with NOT_A_NUMBER. If it's a number below FARE, ask again
    with TOO_FEW.

    Ask at most MAX_ATTEMPTS times in all. If none of the answers is
    good, give up and return 0 as 'paid'."""
    question = ASK
    for attempt in range(MAX_ATTEMPTS):
        answer = interrupt(question)
        if not answer.isdigit():
            question = NOT_A_NUMBER
        elif int(answer) < FARE:
            question = TOO_FEW
        else:
            return {'paid': int(answer)}

    return {'paid': 0}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> ask_fare -> END."""
    builder = StateGraph(FerryState)
    builder.add_node(ask_fare)
    builder.add_edge(START, 'ask_fare')
    builder.add_edge('ask_fare', END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'crossing'}}
    result = graph.invoke({'paid': 0}, config)
    while '__interrupt__' in result:
        answer = input(f'Ferryman: {result['__interrupt__'][0].value}\nYou: ').strip()
        result = graph.invoke(Command(resume=answer), config)
    if result['paid']:
        print(f'The ferryman takes your {result['paid']} coins and pushes off.')
    else:
        print('The ferryman gives up on you, and pushes off alone.')
