"""Day 4 demo: the diary, as a graph for the server.

You don't run this file: the server does, with players.py checking every
request's key. Start it from this day's folder:
    uv run --directory demos langgraph dev --no-browser
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class DiaryState(TypedDict, total=False):
    entry: str
    entries: Annotated[list[str], operator.add]


def write(state: DiaryState) -> dict:
    return {'entries': [state['entry']]}


def make_diary() -> CompiledStateGraph:
    builder = StateGraph(DiaryState)
    builder.add_node(write)
    builder.add_edge(START, 'write')
    builder.add_edge('write', END)
    return builder.compile()
