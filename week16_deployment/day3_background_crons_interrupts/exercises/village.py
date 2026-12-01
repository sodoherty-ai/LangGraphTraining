"""Day 3: the graphs for today's exercises. Done for you.

The server serves them, as langgraph.json, next to this file, says:
    oven    for exercise 1: bakes loaves, slowly, onto the shelf in the store
    ferry   for exercise 2: asks for the fare, with interrupt(), then crosses

Start the server from this day's folder:
    uv run --directory exercises langgraph dev --no-browser
"""

import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import interrupt

BAKE_SECONDS = 3  # baking takes a while
FARE = 2

# ---------- The oven, for exercise 1 ----------


class OvenState(TypedDict, total=False):
    loaves: int  # how many to bake
    on_shelf: int  # how many are on the shelf afterwards


def bake(state: OvenState, runtime: Runtime) -> dict:
    time.sleep(BAKE_SECONDS)
    shelf = runtime.store.get(('bakery',), 'shelf')
    on_shelf = (shelf.value['loaves'] if shelf else 0) + state['loaves']
    runtime.store.put(('bakery',), 'shelf', {'loaves': on_shelf})
    return {'on_shelf': on_shelf}


def make_oven() -> CompiledStateGraph:
    builder = StateGraph(OvenState)
    builder.add_node(bake)
    builder.add_edge(START, 'bake')
    builder.add_edge('bake', END)
    return builder.compile()


# ---------- The ferry, for exercise 2 ----------


class FerryState(TypedDict, total=False):
    place: str  # where the passenger wants to go
    reply: str


def ask_fare(state: FerryState) -> dict:
    answer = interrupt(f'The fare to {state["place"]} is {FARE} copper. Will you pay it?')
    if answer.strip().lower().startswith('y'):
        return {'reply': f'Step aboard. We land at {state["place"]} before the bell.'}

    return {'reply': 'Then you will have to swim. Good luck!'}


def make_ferry() -> CompiledStateGraph:
    builder = StateGraph(FerryState)
    builder.add_node(ask_fare)
    builder.add_edge(START, 'ask_fare')
    builder.add_edge('ask_fare', END)
    return builder.compile()
