"""Day 1, exercise 1: the town crier.

Lanternfell gets ready for the lantern festival: lanterns, then fiddles,
then the bonfire. Each job takes a while, and the town crier calls out
how it's going while the work is still under way.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import time
from collections.abc import Iterator
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

LANTERNS = 40
BATCH = 10  # lanterns hung between each call of the crier
WORK_SECONDS = 0.5  # how long each batch takes, so you can watch the news arrive


class Festival(TypedDict):
    lanterns: int
    fiddles_tuned: bool
    bonfire_lit: bool


def hang_lanterns(state: Festival, runtime: Runtime) -> dict:
    """A node. Hang LANTERNS lanterns, BATCH at a time, and call out after each batch.

    For each batch: wait WORK_SECONDS with time.sleep(), then send
        f'{hung} of {LANTERNS} lanterns hung.'
    with runtime.stream_writer(), where hung is how many are up so far:
    10, then 20, 30 and 40. range(BATCH, LANTERNS + 1, BATCH) counts like
    that. Return {'lanterns': LANTERNS}."""
    for hung in range(BATCH, LANTERNS + 1, BATCH):
        time.sleep(WORK_SECONDS)
        runtime.stream_writer(f'{hung} of {LANTERNS} lanterns hung.')

    return {'lanterns': LANTERNS}


def tune_fiddles(state: Festival, runtime: Runtime) -> dict:
    """Done for you."""
    time.sleep(WORK_SECONDS)
    runtime.stream_writer('The fiddles are tuned.')
    return {'fiddles_tuned': True}


def light_bonfire(state: Festival, runtime: Runtime) -> dict:
    """Done for you."""
    time.sleep(WORK_SECONDS)
    runtime.stream_writer('The bonfire is lit. Let the festival begin!')
    return {'bonfire_lit': True}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> hang_lanterns -> tune_fiddles -> light_bonfire -> END."""
    builder = StateGraph(Festival)
    builder.add_node(hang_lanterns)
    builder.add_node(tune_fiddles)
    builder.add_node(light_bonfire)
    builder.add_edge(START, 'hang_lanterns')
    builder.add_edge('hang_lanterns', 'tune_fiddles')
    builder.add_edge('tune_fiddles', 'light_bonfire')
    builder.add_edge('light_bonfire', END)
    return builder.compile()


def cry_news(graph: CompiledStateGraph, start: dict) -> Iterator[str]:
    """Yield each piece of news, the moment a node sends it.

    Stream the graph from start with stream_mode='custom', and yield
    every message that comes out."""
    yield from graph.stream(start, stream_mode='custom')


def main() -> None:
    graph = build_graph()
    start = {'lanterns': 0, 'fiddles_tuned': False, 'bonfire_lit': False}
    print('Hear ye, hear ye!')
    for news in cry_news(graph, start):
        print(news)


if __name__ == '__main__':
    main()
