"""Day 4, exercise 2 (challenge): build a graph from a list of steps. (Reference solution)

Graphs are just Python objects, so you can build them with loops and
data instead of writing every add_edge by hand. That is how real systems
assemble graphs from config. The instructions are in build_pipeline().

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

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
    """Build and compile a graph that runs the steps in the given order.

    `steps` is a list of (name, function) pairs. The graph is:

        START -> steps[0] -> steps[1] -> ... -> steps[-1] -> END

    Rules:
    - Use add_node and add_edge. Do NOT use add_sequence for this one.
    - Raise ValueError if steps is empty.
    - Use the names given, so graph.get_graph().nodes includes them.
    """
    if not steps:
        raise ValueError('A pipeline needs at least one step')

    builder = StateGraph(NumberState)
    for name, node in steps:
        builder.add_node(name, node)

    names = [name for name, node in steps]
    builder.add_edge(START, names[0])
    for current, following in zip(names, names[1:]):
        builder.add_edge(current, following)

    builder.add_edge(names[-1], END)
    return builder.compile()
