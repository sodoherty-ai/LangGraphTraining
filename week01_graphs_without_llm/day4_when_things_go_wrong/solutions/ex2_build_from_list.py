"""Day 4, exercise 2 (challenge): build a graph from a list of steps. (Reference solution)"""

from collections.abc import Callable
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class NumberState(TypedDict):
    value: int


# A type alias, to keep the type hint below readable. A Step is any function
# that takes a NumberState and returns a dict: in other words, a node.
Step = Callable[[NumberState], dict]


def build_pipeline(steps: list[tuple[str, Step]]) -> CompiledStateGraph:
    if not steps:
        raise ValueError('A pipeline needs at least one step')

    builder = StateGraph(NumberState)
    for name, fn in steps:
        builder.add_node(name, fn)

    names = [name for name, _ in steps]
    builder.add_edge(START, names[0])
    for current, following in zip(names, names[1:]):
        builder.add_edge(current, following)
    builder.add_edge(names[-1], END)
    return builder.compile()
