"""Day 1, exercise 1: the morning watch.

At dawn, three scouts ride out of Grafholt at the same time, one up each
road, and the captain hears their reports together. The nodes are done
for you. Give sightings a reducer, then write build_graph().

    START -> muster -> north, east, west (at the same time) -> report -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_morning_watch.py
"""

import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

RIDE_SECONDS = 1


class WatchState(TypedDict):
    # The three scouts all write sightings in the same step, so it needs
    # a reducer that keeps every write. Add operator.add with Annotated.
    sightings: Annotated[list[str], operator.add]
    report: str


def muster(state: WatchState) -> dict:
    print('The scouts ride out at dawn.')
    return {}


def north(state: WatchState) -> dict:
    time.sleep(RIDE_SECONDS)
    return {'sightings': ['north: wolf tracks by the Watchtower']}


def east(state: WatchState) -> dict:
    time.sleep(RIDE_SECONDS)
    return {'sightings': ['east: the river ford is flooded']}


def west(state: WatchState) -> dict:
    time.sleep(RIDE_SECONDS)
    return {'sightings': ['west: all quiet']}


def report(state: WatchState) -> dict:
    lines = '\n'.join(f'  {sighting}' for sighting in sorted(state['sightings']))
    return {'report': f'The scouts report:\n{lines}'}


def build_graph() -> CompiledStateGraph:
    """Add the five nodes. Then the edges: START to muster, an edge from
    muster to each scout (fan out), an edge from each scout to report
    (fan in), and report to END."""
    builder = StateGraph(WatchState)
    builder.add_node('muster', muster)
    builder.add_node('north', north)
    builder.add_node('east', east)
    builder.add_node('west', west)
    builder.add_node('report', report)
    builder.add_edge(START, 'muster')

    builder.add_edge('muster', 'north')
    builder.add_edge('muster', 'east')
    builder.add_edge('muster', 'west')

    builder.add_edge('north', 'report')
    builder.add_edge('east', 'report')
    builder.add_edge('west', 'report')
    builder.add_edge('report', END)
    return builder.compile()


def main() -> None:
    started = time.monotonic()
    result = build_graph().invoke({'sightings': []})
    print(result['report'])
    print(f'The watch took {time.monotonic() - started:.1f} seconds.')


if __name__ == '__main__':
    main()
