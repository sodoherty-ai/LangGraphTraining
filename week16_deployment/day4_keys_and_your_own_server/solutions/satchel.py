"""Day 4: the satchel, for exercise 1. Done for you.

Each player's satchel is a thread. The server serves it, with your
gatekeeper checking every request, as langgraph.json says. Start it from
this day's folder:
    uv run --directory exercises langgraph dev --no-browser
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class SatchelState(TypedDict, total=False):
    item: str
    items: Annotated[list[str], operator.add]


def pack(state: SatchelState) -> dict:
    return {'items': [state['item']]}


def make_satchel() -> CompiledStateGraph:
    builder = StateGraph(SatchelState)
    builder.add_node(pack)
    builder.add_edge(START, 'pack')
    builder.add_edge('pack', END)
    return builder.compile()
