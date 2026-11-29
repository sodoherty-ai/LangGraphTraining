"""Day 3, exercise 1: the three tables.

Friday night at the Lantern Inn, and every table orders at once. Each
dish takes a while to cook. An async kitchen starts every dish straight
away, so the last table isn't kept waiting for the first two.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import asyncio
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

COOK_SECONDS = 1
MENU = {'stew': 'a bowl of rabbit stew', 'pie': 'a slice of apple pie', 'bread': 'warm bread'}


class Order(TypedDict):
    table: int
    asked_for: str
    served: str


async def cook(state: Order) -> dict:
    """An async node. Cook what the table asked for.

    Wait COOK_SECONDS with await asyncio.sleep(), not time.sleep(). Then
    return {'served': f'Table {table}: {dish}'}, where dish is
    MENU[asked_for], or 'a cup of water' if the menu doesn't have it."""
    await asyncio.sleep(COOK_SECONDS)
    dish = MENU.get(state['asked_for'], 'a cup of water')
    return {'served': f'Table {state["table"]}: {dish}'}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> cook -> END."""
    builder = StateGraph(Order)
    builder.add_node(cook)
    builder.add_edge(START, 'cook')
    builder.add_edge('cook', END)
    return builder.compile()


async def serve_all(graph: CompiledStateGraph, orders: list[str]) -> list[str]:
    """Cook every order at once, and return what each table was served, in order.

    Table numbers start at 1: the first order is table 1. For each order,
    make graph.ainvoke({'table': table, 'asked_for': order, 'served': ''}),
    without awaiting it yet. Then await asyncio.gather() of them all, and
    return the 'served' of each result. gather() gives the results in the
    same order as you passed them in."""
    cooking = [
        graph.ainvoke({'table': table, 'asked_for': order, 'served': ''})
        for table, order in enumerate(orders, start=1)
    ]
    results = await asyncio.gather(*cooking)
    return [result['served'] for result in results]


def main() -> None:
    orders = ['stew', 'pie', 'dragon']
    print(f'{len(orders)} tables order at once: {", ".join(orders)}')
    started = time.monotonic()
    for served in asyncio.run(serve_all(build_graph(), orders)):
        print(f'  {served}')

    print(f'All served in {time.monotonic() - started:.1f} seconds.')


if __name__ == '__main__':
    main()
