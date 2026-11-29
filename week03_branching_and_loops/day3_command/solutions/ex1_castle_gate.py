"""Day 3, exercise 1: the castle gate. (Reference solution)

A guard checks the password, sets a message, and sends the visitor on,
all in one Command:

    START -> guard -> courtyard or moat -> END

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

PASSWORD = 'swordfish'


class GateState(TypedDict, total=False):
    password: str
    message: str
    where: str


def guard(state: GateState) -> Command[Literal['courtyard', 'moat']]:
    """Check the visitor's password, ignoring case and spaces at the ends.

    Right password: Command(update={'message': 'The gate opens.'}, goto='courtyard')
    Wrong password: Command(update={'message': 'Wrong!'}, goto='moat')
    """
    if state['password'].strip().lower() == PASSWORD:
        return Command(update={'message': 'The gate opens.'}, goto='courtyard')

    return Command(update={'message': 'Wrong!'}, goto='moat')


def courtyard(state: GateState) -> dict:
    return {'where': 'in the courtyard'}


def moat(state: GateState) -> dict:
    return {'where': 'in the moat'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(GateState)
    builder.add_node(guard)
    builder.add_node(courtyard)
    builder.add_node(moat)
    builder.add_edge(START, 'guard')
    builder.add_edge('courtyard', END)
    builder.add_edge('moat', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    print(graph.invoke({'password': ' Swordfish '}))
    print(graph.invoke({'password': 'open sesame'}))
