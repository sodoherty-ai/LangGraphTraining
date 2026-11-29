"""Day 1 demo: the bakery, streamed.

Run it from this day's folder. It doesn't need .env:
    uv run demos/the_bakery.py

The baker's morning is a small graph: bake, then load the cart, then
deliver. The baker also calls out what's happening inside each step. The
graph runs four times, streamed a different way each time. The numbered
comments match the lesson.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime


class Bakery(TypedDict):
    loaves: int
    on_cart: int
    log: Annotated[list[str], operator.add]


def bake(state: Bakery, runtime: Runtime) -> dict:
    # 3. runtime.stream_writer sends anything you like, in the middle of a
    #    step. It goes out at once, even though the step isn't finished.
    runtime.stream_writer('The oven is hot.')
    runtime.stream_writer('The bread is rising.')
    return {'loaves': 12, 'log': ['Twelve loaves out of the oven.']}


def load_cart(state: Bakery) -> dict:
    return {'on_cart': state['loaves'], 'log': ['The cart is loaded.']}


def deliver(state: Bakery, runtime: Runtime) -> dict:
    runtime.stream_writer('The cart rattles down the hill.')
    return {'on_cart': 0, 'log': [f'{state["on_cart"]} loaves delivered to the inn.']}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(Bakery)
    builder.add_node(bake)
    builder.add_node(load_cart)
    builder.add_node(deliver)
    builder.add_edge(START, 'bake')
    builder.add_edge('bake', 'load_cart')
    builder.add_edge('load_cart', 'deliver')
    builder.add_edge('deliver', END)
    return builder.compile()


graph = build_graph()
start = {'loaves': 0, 'on_cart': 0, 'log': []}

# 1. stream_mode='values' gives the whole state after every step.
print("stream_mode='values':")
for state in graph.stream(start, stream_mode='values'):
    print(' ', state)

# 2. stream_mode='updates' gives only what each node returned, under its name.
print("\nstream_mode='updates':")
for update in graph.stream(start, stream_mode='updates'):
    print(' ', update)

# 3. stream_mode='custom' gives whatever the nodes sent with their stream_writer.
print("\nstream_mode='custom':")
for message in graph.stream(start, stream_mode='custom'):
    print(' ', message)

# 4. Ask for more than one mode, with version='v2', and every part is a dict
#    that says which mode it came from.
print("\nstream_mode=['updates', 'custom'], version='v2':")
for part in graph.stream(start, stream_mode=['updates', 'custom'], version='v2'):
    print(' ', part['type'], part['data'])
