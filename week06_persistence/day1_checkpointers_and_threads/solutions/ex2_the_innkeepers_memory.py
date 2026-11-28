"""Day 1, exercise 2: the innkeeper's memory. (Reference solution)

The innkeeper books rooms, and remembers how many nights each guest has
stayed. Read the saved state with get_state(), without booking anything.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

PRICE_PER_NIGHT = 4


class InnState(TypedDict):
    nights: Annotated[int, operator.add]  # nights stayed so far, added up
    bill: int  # gold owed for all those nights


def book(state: InnState) -> dict:
    """Done for you. Work out the bill for every night so far."""
    return {'bill': state['nights'] * PRICE_PER_NIGHT}


def build_graph() -> CompiledStateGraph:
    """Done for you. The inn's graph, with its own checkpointer."""
    builder = StateGraph(InnState)
    builder.add_node(book)
    builder.add_edge(START, 'book')
    builder.add_edge('book', END)
    return builder.compile(checkpointer=InMemorySaver())


def guest_config(guest: str) -> dict:
    """Return the config for the guest's thread. The guest's name is the
    thread_id."""
    return {'configurable': {'thread_id': guest}}


def nights_stayed(graph: CompiledStateGraph, guest: str) -> int:
    """Return how many nights the guest has stayed, read with get_state().

    A guest who has never stayed has a thread with no values at all: an
    empty dict. Return 0 for them."""
    values = graph.get_state(guest_config(guest)).values
    return values.get('nights', 0)


if __name__ == '__main__':
    graph = build_graph()
    graph.invoke({'nights': 2}, guest_config('tam'))
    graph.invoke({'nights': 1}, guest_config('tam'))
    for guest in ['tam', 'mara']:
        print(f'{guest}: {nights_stayed(graph, guest)} nights')
