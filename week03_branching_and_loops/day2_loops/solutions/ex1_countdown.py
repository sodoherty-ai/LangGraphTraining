"""Day 2, exercise 1: countdown. (Reference solution)

A rocket counts down, then launches:

    START -> tick -> (route_countdown) -> tick again, or launch -> END

Write the router, then add the conditional edge that makes the loop.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class RocketState(TypedDict, total=False):
    count: int
    log: Annotated[list[str], operator.add]


def tick(state: RocketState) -> dict:
    return {'log': [f'{state['count']}...'], 'count': state['count'] - 1}


def launch(state: RocketState) -> dict:
    return {'log': ['Lift off!']}


def route_countdown(state: RocketState) -> Literal['tick', 'launch']:
    """While count is more than 0, go round again ('tick'). Then 'launch'."""
    if state['count'] > 0:
        return 'tick'

    return 'launch'


def build_graph() -> CompiledStateGraph:
    """Add a conditional edge from 'tick' that uses route_countdown.

    build_graph().invoke({'count': 3})['log'] is then
        ['3...', '2...', '1...', 'Lift off!']
    """
    builder = StateGraph(RocketState)
    builder.add_node(tick)
    builder.add_node(launch)
    builder.add_edge(START, 'tick')
    builder.add_conditional_edges('tick', route_countdown)
    builder.add_edge('launch', END)
    return builder.compile()


if __name__ == '__main__':
    for line in build_graph().invoke({'count': 3})['log']:
        print(line)
