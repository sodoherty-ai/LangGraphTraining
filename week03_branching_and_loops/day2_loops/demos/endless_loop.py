"""Day 2 demo: a loop that never ends, and the recursion limit.

Run it from this day's folder:
    uv run demos/endless_loop.py

A kettle heats up until it reaches 100 degrees. But the router has a bug,
so the kettle never stops. The numbered comments match the lesson.
"""

from typing import Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class KettleState(TypedDict, total=False):
    temperature: int


def heat(state: KettleState) -> dict:
    return {'temperature': state['temperature'] + 15}


# 1. The bug: the temperature goes 20, 35, 50 ... 95, 110. It is never
#    exactly 100, so this never returns END.
def route_kettle(state: KettleState) -> Literal['heat', '__end__']:
    if state['temperature'] == 100:
        return END

    return 'heat'


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(KettleState)
    builder.add_node(heat)
    builder.add_edge(START, 'heat')
    builder.add_conditional_edges('heat', route_kettle)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()

    # 2. The recursion limit stops the run after a number of steps, and
    #    raises GraphRecursionError. You set it in the config, the second
    #    argument to invoke().
    try:
        graph.invoke({'temperature': 20}, {'recursion_limit': 10})
    except GraphRecursionError as error:
        print('Stopped:', str(error).splitlines()[0])

    # 3. A run that finishes in time is unaffected. Starting at 25, the
    #    kettle hits exactly 100 after five steps.
    print('From 25:', graph.invoke({'temperature': 25}, {'recursion_limit': 10}))
