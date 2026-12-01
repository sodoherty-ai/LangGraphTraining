"""Day 2 demo: the map room.

Run it from this day's folder:
    uv run demos/the_map_room.py

Travellers ask the map-maker of Grafholt for the way from one place to
another. Working out a route takes a while, but the way from the gate
to the ruins is the same whoever asks. So the map room keeps every
route it works out, for a short time. No model is needed. The numbered
comments match the lesson.
"""

import time
from typing import TypedDict

from langgraph.cache.memory import InMemoryCache
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import CachePolicy

THINKING_SECONDS = 1
KEEP_SECONDS = 2  # how long the map room keeps a route
ROUTES = {
    ('gate', 'ruins'): 'north to the wood, then east',
    ('gate', 'tower'): 'north to the wood, east to the ruins, north to the crypt, then east',
}


class MapState(TypedDict, total=False):
    traveller: str
    start: str
    goal: str
    route: str


def work_out_route(state: MapState) -> dict:
    time.sleep(THINKING_SECONDS)
    return {'route': ROUTES[(state['start'], state['goal'])]}


# 2. The key: only what the route depends on. Not the traveller.
def route_key(state: MapState) -> str:
    return f'{state["start"]} to {state["goal"]}'


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MapState)

    # 1. A cache policy on the node, and a cache for the whole graph.
    policy = CachePolicy(key_func=route_key, ttl=KEEP_SECONDS)
    builder.add_node('work_out_route', work_out_route, cache_policy=policy)
    builder.add_edge(START, 'work_out_route')
    builder.add_edge('work_out_route', END)
    return builder.compile(cache=InMemoryCache())


def ask(graph: CompiledStateGraph, traveller: str, start: str, goal: str) -> None:
    started = time.monotonic()
    question = {'traveller': traveller, 'start': start, 'goal': goal}

    # 3. A cached answer is marked in the stream's metadata.
    for update in graph.stream(question, stream_mode='updates'):
        cached = update.get('__metadata__', {}).get('cached', False)
        route = update['work_out_route']['route']

    how = 'from the cache' if cached else 'worked out'
    seconds = time.monotonic() - started
    print(f'  {traveller}, {start} to {goal}: {route} ({how}, {seconds:.1f}s)')


def main() -> None:
    graph = build_graph()
    ask(graph, 'Brin', 'gate', 'tower')
    ask(graph, 'Wren', 'gate', 'tower')
    ask(graph, 'Brin', 'gate', 'ruins')

    # 4. After KEEP_SECONDS, the cached route is forgotten.
    print(f'  ... {KEEP_SECONDS} seconds later ...')
    time.sleep(KEEP_SECONDS)
    ask(graph, 'Oskar', 'gate', 'tower')


if __name__ == '__main__':
    main()
