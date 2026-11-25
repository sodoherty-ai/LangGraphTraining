"""Day 1, exercise 1: pack your bag, the reducer way. (Reference solution)

The same three nodes as week 1's pack-your-bag, but this time the nodes
are already written the short way. Fix the state, not the nodes.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class BagState(TypedDict, total=False):
    """Give `bag` a reducer so that each node's items are ADDED to the bag.

    Change only the type of `bag`. Don't touch the nodes or the graph.
    When it works, build_graph().invoke({'bag': ['map']}) ends with
        {'bag': ['map', 'bread', 'apple', 'rope', 'torch'], 'item_count': 5}

    Hint: Section 2 of demos/reducers.py.
    """

    bag: Annotated[list[str], operator.add]
    item_count: int


def pack_food(state: BagState) -> dict:
    return {'bag': ['bread', 'apple']}


def pack_tools(state: BagState) -> dict:
    return {'bag': ['rope', 'torch']}


def count_items(state: BagState) -> dict:
    return {'item_count': len(state['bag'])}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(BagState)
    builder.add_sequence([pack_food, pack_tools, count_items])
    builder.add_edge(START, 'pack_food')
    builder.add_edge('count_items', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'bag': ['map']}))
