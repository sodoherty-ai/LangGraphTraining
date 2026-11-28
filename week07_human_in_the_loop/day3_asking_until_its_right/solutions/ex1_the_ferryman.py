"""Day 3, exercise 1: the ferryman. (Reference solution)

The ferryman won't push off until he's been offered a proper fare. He
keeps asking until the answer is a number, and at least three coins.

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


class FerryState(TypedDict):
    paid: int


def ask_fare(state: FerryState) -> dict:
    """Ask with interrupt(ASK). Keep asking until the answer is a whole
    number of at least FARE coins, then return it as 'paid', as an int.

    If an answer isn't made of digits (answer.isdigit() is False), ask
    again with NOT_A_NUMBER. If it's a number below FARE, ask again
    with TOO_FEW."""
    question = ASK
    while True:
        answer = interrupt(question)
        if not answer.isdigit():
            question = NOT_A_NUMBER
        elif int(answer) < FARE:
            question = TOO_FEW
        else:
            return {'paid': int(answer)}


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
    print(f'The ferryman takes your {result['paid']} coins and pushes off.')
