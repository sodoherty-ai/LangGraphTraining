"""Day 4 demo: finding out which way a graph went.

Run it from this day's folder:
    uv run demos/which_way.py

A post office sorts parcels. Small parcels go by post. Big ones are
weighed again, in a loop, until two weighings agree, then go by van.
The numbered comments match the lesson.
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command


class ParcelState(TypedDict, total=False):
    readings: list[int]  # what the scales will show, one reading per weighing
    weighings: Annotated[list[int], operator.add]
    sent_by: str


def weigh(state: ParcelState) -> dict:
    reading = state['readings'][len(state['weighings'])]
    return {'weighings': [reading]}


def route_by_size(state: ParcelState) -> Literal['by_post', 'weigh_again']:
    return 'by_post' if state['weighings'][0] < 2 else 'weigh_again'


def weigh_again(state: ParcelState) -> Command[Literal['weigh_again', 'by_van']]:
    reading = state['readings'][len(state['weighings'])]
    if reading == state['weighings'][-1]:
        return Command(update={'weighings': [reading]}, goto='by_van')

    return Command(update={'weighings': [reading]}, goto='weigh_again')


def by_post(state: ParcelState) -> dict:
    return {'sent_by': 'post'}


def by_van(state: ParcelState) -> dict:
    return {'sent_by': 'van'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(ParcelState)
    for node in [weigh, weigh_again, by_post, by_van]:
        builder.add_node(node)

    builder.add_edge(START, 'weigh')
    builder.add_conditional_edges('weigh', route_by_size)
    builder.add_edge('by_post', END)
    builder.add_edge('by_van', END)
    return builder.compile()


def path_taken(graph: CompiledStateGraph, start: dict) -> list[str]:
    """2. Stream with stream_mode='updates', and keep just the node names."""
    path = []
    for update in graph.stream(start, stream_mode='updates'):
        path.extend(update)

    return path


if __name__ == '__main__':
    graph = build_graph()

    # 1. Each update from stream() is {node_name: what it returned}.
    for update in graph.stream({'readings': [5, 6, 6]}, stream_mode='updates'):
        print(update)

    # 3. The path on its own is often all you need.
    print('Light parcel:', path_taken(graph, {'readings': [1]}))
    print('Heavy parcel:', path_taken(graph, {'readings': [5, 6, 6]}))
