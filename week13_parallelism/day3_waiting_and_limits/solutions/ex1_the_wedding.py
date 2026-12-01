"""Day 3, exercise 1: the wedding.

Guests travel to a wedding in Grafholt, all at the same time. Guests
from this side of the river walk straight to the feast. Guests from
across the river wait for the ferry, which brings them over together:
one more step. The feast must start once, when every guest is there.
Write travel(), then build_graph().

    START -> travel (one for each guest) -> feast -> END
                    \\-> ferry (across the river) -> feast

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_wedding.py
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, Send

GUESTS = {'Aunt Hilde': False, 'Brin': False, 'Cousin Oskar': True, 'Wren': True}


class WeddingState(TypedDict):
    guests: dict[str, bool]  # each guest, and whether they live across the river
    at_ferry: Annotated[list[str], operator.add]
    arrived: Annotated[list[str], operator.add]
    feasts: Annotated[int, operator.add]  # how many times the feast started
    toast: str


class Guest(TypedDict):
    name: str
    across_river: bool


def route_guests(state: WeddingState) -> list[Send]:
    return [
        Send('travel', {'name': name, 'across_river': across})
        for name, across in state['guests'].items()
    ]


def travel(guest: Guest) -> Command[Literal['ferry', 'feast']]:
    """One guest travels.

    A guest from across the river waits at the ferry:
        Command(goto='ferry', update={'at_ferry': [their name]})
    Anyone else has arrived:
        Command(goto='feast', update={'arrived': [their name]})"""
    if guest['across_river']:
        return Command(goto='ferry', update={'at_ferry': [guest['name']]})

    return Command(goto='feast', update={'arrived': [guest['name']]})


def ferry(state: WeddingState) -> dict:
    """Done for you. The ferry brings everyone waiting over together."""
    return {'arrived': [f'{name} (by ferry)' for name in state['at_ferry']]}


def feast(state: WeddingState) -> dict:
    guests = ', '.join(sorted(state['arrived']))
    print(f'The feast starts, with: {guests}')
    return {'feasts': 1, 'toast': f'To the happy couple, from {len(state["arrived"])} guests!'}


def build_graph() -> CompiledStateGraph:
    """Add the nodes travel, ferry and feast. Give feast defer=True, so it
    waits until nothing else is left to run. travel says where it goes
    next with a Command, so it needs no edges out.

    Then the edges: a conditional edge from START with route_guests and
    the list ['travel'], an edge from ferry to feast, and feast to END."""
    builder = StateGraph(WeddingState)
    builder.add_node('travel', travel)
    builder.add_node('ferry', ferry)
    builder.add_node('feast', feast, defer=True)
    builder.add_conditional_edges(START, route_guests, ['travel'])
    builder.add_edge('ferry', 'feast')
    builder.add_edge('feast', END)
    return builder.compile()


def main() -> None:
    result = build_graph().invoke({'guests': GUESTS, 'at_ferry': [], 'arrived': [], 'feasts': 0})
    print(result['toast'])


if __name__ == '__main__':
    main()
