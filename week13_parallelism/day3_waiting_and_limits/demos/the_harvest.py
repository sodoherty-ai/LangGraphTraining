"""Day 3 demo: the harvest.

Run it from this day's folder:
    uv run demos/the_harvest.py

Grafholt brings in the harvest. The orchard and the hives take one step
each, but the wheat field takes two: cut, then thresh. The market should
open once, with everything. Then six carts take grain to the mill, which
has room for only two at a time. No model is needed. The numbered
comments match the lesson.
"""

import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

CART_SECONDS = 1


class HarvestState(TypedDict):
    goods: Annotated[list[str], operator.add]
    carts: list[str]
    milled: Annotated[list[str], operator.add]


class Cart(TypedDict):
    name: str


def orchard(state: HarvestState) -> dict:
    return {'goods': ['apples']}


def hives(state: HarvestState) -> dict:
    return {'goods': ['honey']}


def cut(state: HarvestState) -> dict:
    return {}


def thresh(state: HarvestState) -> dict:
    return {'goods': ['wheat']}


def market(state: HarvestState) -> dict:
    print(f'  The market opens with: {", ".join(sorted(state["goods"]))}')
    return {}


# 1 and 2. The same graph, with or without defer on the market.
def build_harvest(defer: bool) -> CompiledStateGraph:
    builder = StateGraph(HarvestState)
    builder.add_node('orchard', orchard)
    builder.add_node('hives', hives)
    builder.add_node('cut', cut)
    builder.add_node('thresh', thresh)
    builder.add_node('market', market, defer=defer)
    builder.add_edge(START, 'orchard')
    builder.add_edge(START, 'hives')
    builder.add_edge(START, 'cut')
    builder.add_edge('cut', 'thresh')
    builder.add_edge('orchard', 'market')
    builder.add_edge('hives', 'market')
    builder.add_edge('thresh', 'market')
    builder.add_edge('market', END)
    return builder.compile()


def route_carts(state: HarvestState) -> list[Send]:
    return [Send('mill', {'name': name}) for name in state['carts']]


def mill(cart: Cart) -> dict:
    time.sleep(CART_SECONDS)
    return {'milled': [cart['name']]}


def build_mill() -> CompiledStateGraph:
    builder = StateGraph(HarvestState)
    builder.add_node('mill', mill)
    builder.add_conditional_edges(START, route_carts, ['mill'])
    builder.add_edge('mill', END)
    return builder.compile()


def main() -> None:
    # 1. Without defer, the market opens as soon as anything reaches it.
    print('Without defer:')
    build_harvest(defer=False).invoke({'goods': []})

    # 2. With defer=True, it waits until there's nothing else left to run.
    print('With defer=True:')
    build_harvest(defer=True).invoke({'goods': []})

    # 3. Six carts, with no limit, then with room for two at a time.
    carts = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth']
    mill_graph = build_mill()
    started = time.monotonic()
    mill_graph.invoke({'carts': carts, 'milled': []})
    print(f'\nSix carts, no limit: {time.monotonic() - started:.1f} seconds')

    started = time.monotonic()
    mill_graph.invoke({'carts': carts, 'milled': []}, {'max_concurrency': 2})
    print(f'Six carts, two at a time: {time.monotonic() - started:.1f} seconds')


if __name__ == '__main__':
    main()
