"""Day 3 demo: the sleepy cook.

Run it from this day's folder. It doesn't need .env:
    uv run demos/the_sleepy_cook.py

The same kitchen, all at once with ainvoke(), but this cook's node is
async def and still calls time.sleep(). It's meant to go wrong: watch how
long the three dishes take.
"""

import asyncio
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

COOK_SECONDS = 1
GUESTS = ['Ada', 'Bram', 'Wren']


class Order(TypedDict):
    guest: str
    dish: str


async def sleepy_cook(state: Order) -> dict:
    time.sleep(COOK_SECONDS)  # no await: the whole kitchen stops while this one waits
    return {'dish': f'stew for {state["guest"]}'}


async def all_at_once() -> None:
    builder = StateGraph(Order)
    builder.add_node('cook', sleepy_cook)
    builder.add_edge(START, 'cook')
    builder.add_edge('cook', END)
    graph = builder.compile()
    started = time.monotonic()
    orders = [graph.ainvoke({'guest': guest, 'dish': ''}) for guest in GUESTS]
    for result in await asyncio.gather(*orders):
        print(f'  Served {result["dish"]}')

    print(f'  Took {time.monotonic() - started:.1f} seconds')


print('All at once, but the async node calls time.sleep():')
asyncio.run(all_at_once())
