"""Day 1 demo: the feast.

Run it from this day's folder:
    uv run demos/the_feast.py

Grafholt is holding a feast. The cook, the baker and the brewer each
take a second to make their part, and they work at the same time. Then
the steward serves it all. No model is needed today. The numbered
comments match the lesson.
"""

import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

WORK_SECONDS = 1  # how long each of them takes


# 3. The state. dishes has a reducer, so three nodes can write it in one step.
class FeastState(TypedDict):
    guests: int
    dishes: Annotated[list[str], operator.add]
    seen_by_brewer: list[str]
    served: str


def plan(state: FeastState) -> dict:
    return {'guests': 40}


def cook(state: FeastState) -> dict:
    time.sleep(WORK_SECONDS)
    return {'dishes': [f'roast boar for {state["guests"]}']}


def bake(state: FeastState) -> dict:
    time.sleep(WORK_SECONDS)
    return {'dishes': ['honey bread']}


# 2. The brewer reads dishes too. What does it see?
def brew(state: FeastState) -> dict:
    time.sleep(WORK_SECONDS)
    return {'dishes': ['apple cider'], 'seen_by_brewer': list(state['dishes'])}


def serve(state: FeastState) -> dict:
    return {'served': ', '.join(sorted(state['dishes']))}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(FeastState)
    builder.add_node('plan', plan)
    builder.add_node('cook', cook)
    builder.add_node('bake', bake)
    builder.add_node('brew', brew)
    builder.add_node('serve', serve)
    builder.add_edge(START, 'plan')

    # 1. Fan out: three edges leave plan, so all three run in the next step.
    builder.add_edge('plan', 'cook')
    builder.add_edge('plan', 'bake')
    builder.add_edge('plan', 'brew')

    # Fan in: an edge from each of them to serve. Serve runs once, after all three.
    builder.add_edge('cook', 'serve')
    builder.add_edge('bake', 'serve')
    builder.add_edge('brew', 'serve')
    builder.add_edge('serve', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()

    # 1. Three jobs of one second each. How long does the feast take?
    started = time.monotonic()
    result = graph.invoke({'dishes': []})
    seconds = time.monotonic() - started
    print(f'Served: {result["served"]}')
    print(f'That took {seconds:.1f} seconds, not {3 * WORK_SECONDS}.')

    # 2. Each step's nodes all start from the same state.
    print(f'The brewer saw these dishes: {result["seen_by_brewer"]}')

    # 1. The dishes after each step. stream_mode='values' gives the state once a step.
    print('\nThe dishes, step by step:')
    for step, values in enumerate(graph.stream({'dishes': []}, stream_mode='values')):
        if step == 0:
            print(f'  your input:   {values["dishes"]}')
        else:
            print(f'  after step {step}: {values["dishes"]}')


if __name__ == '__main__':
    main()
