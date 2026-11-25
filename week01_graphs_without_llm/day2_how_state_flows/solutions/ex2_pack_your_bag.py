"""Day 2, exercise 2: pack your bag. (Reference solution)

Before an adventure, three nodes pack your bag in turn:

    START -> pack_food -> pack_tools -> count_items -> END

Each packing node should ADD to the bag. Right now they don't: run this
file and you'll see the bag ends up with almost nothing in it.

Your task
---------
Fix `pack_food` and `pack_tools` so that

    build_graph().invoke({'bag': ['map']})

ends with

    {'bag': ['map', 'bread', 'apple', 'rope', 'torch'], 'item_count': 5}

Items must stay in that order: what was already in the bag first, then
the food, then the tools.

Hint: rule 2 from today's lesson. Don't change the graph or count_items.

Check your work (from this day's folder)
----------------------------------------
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class BagState(TypedDict, total=False):
    bag: list[str]
    item_count: int


def pack_food(state: BagState) -> dict:
    return {'bag': state['bag'] + ['bread', 'apple']}


def pack_tools(state: BagState) -> dict:
    return {'bag': state['bag'] + ['rope', 'torch']}


def count_items(state: BagState) -> dict:
    return {'item_count': len(state['bag'])}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(BagState)
    builder.add_sequence([pack_food, pack_tools, count_items])
    builder.add_edge(START, 'pack_food')
    builder.add_edge('count_items', END)
    return builder.compile()


def main() -> None:
    print(build_graph().invoke({'bag': ['map']}))


if __name__ == '__main__':
    main()
