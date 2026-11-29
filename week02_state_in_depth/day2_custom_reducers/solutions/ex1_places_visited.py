"""Day 2, exercise 1: places visited. (Reference solution)

Three nodes each report the places the hero walked through. Write a
reducer that keeps every place once, in the order it was first visited.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


def add_unique(current: list[str], update: list[str]) -> list[str]:
    """Return a NEW list: everything in `current`, then each item in `update`
    that isn't in the list yet. Keep the order, and keep each item once.

        add_unique(['gate', 'well'], ['well', 'tower', 'tower'])
            -> ['gate', 'well', 'tower']

    Don't change `current` or `update`. Build a new list and return it.
    """
    places = list(current)
    for place in update:
        if place not in places:
            places.append(place)

    return places


class TripState(TypedDict, total=False):
    places: Annotated[list[str], add_unique]


def visit_gate(state: TripState) -> dict:
    return {'places': ['gate']}


def visit_well(state: TripState) -> dict:
    return {'places': ['gate', 'well']}


def visit_tower(state: TripState) -> dict:
    return {'places': ['well', 'tower']}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(TripState)
    builder.add_sequence([visit_gate, visit_well, visit_tower])
    builder.add_edge(START, 'visit_gate')
    builder.add_edge('visit_tower', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({}))
