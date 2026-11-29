"""Day 3 demo: the busy kitchen.

Run it from this day's folder. It doesn't need .env:
    uv run demos/the_busy_kitchen.py

Three guests order at once, and each dish takes a second to cook. First
the kitchen cooks them one after another. Then it uses async, and starts
the next dish while the first one simmers. The numbered comments match
the lesson.
"""

import asyncio
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

COOK_SECONDS = 1
GUESTS = ['Ada', 'Bram', 'Wren']


class Order(TypedDict):
    guest: str
    dish: str


def cook(state: Order) -> dict:
    time.sleep(COOK_SECONDS)  # the stew simmers, and the cook just waits
    return {'dish': f'stew for {state["guest"]}'}


# 1. An async node is written with async def. Where it waits, it says
#    await, and while it waits, Python can get on with something else.
async def cook_async(state: Order) -> dict:
    await asyncio.sleep(COOK_SECONDS)
    return {'dish': f'stew for {state["guest"]}'}


def build_graph(node) -> CompiledStateGraph:
    builder = StateGraph(Order)
    builder.add_node('cook', node)
    builder.add_edge(START, 'cook')
    builder.add_edge('cook', END)
    return builder.compile()


def one_after_another() -> None:
    graph = build_graph(cook)
    started = time.monotonic()
    for guest in GUESTS:
        result = graph.invoke({'guest': guest, 'dish': ''})
        print(f'  Served {result["dish"]}')

    print(f'  Took {time.monotonic() - started:.1f} seconds')


async def all_at_once() -> None:
    graph = build_graph(cook_async)
    started = time.monotonic()

    # 2. ainvoke() is the async invoke(). It gives back something to await.
    #    asyncio.gather() runs them all at once, and waits for every one.
    orders = [graph.ainvoke({'guest': guest, 'dish': ''}) for guest in GUESTS]
    results = await asyncio.gather(*orders)
    for result in results:
        print(f'  Served {result["dish"]}')

    print(f'  Took {time.monotonic() - started:.1f} seconds')


print('One after another, with invoke():')
one_after_another()

# 3. asyncio.run() starts async code from ordinary code, and waits for it.
print('\nAll at once, with async nodes and ainvoke():')
asyncio.run(all_at_once())
