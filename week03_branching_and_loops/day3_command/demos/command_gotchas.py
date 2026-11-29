"""Day 3 demo: two ways Command can surprise you.

Run it from this day's folder:
    uv run demos/command_gotchas.py

The nodes are first, under '# Section N' comments. The block at the
bottom runs each section in order, under the same comments.
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class TrailState(TypedDict, total=False):
    visited: Annotated[list[str], operator.add]


def left(state: TrailState) -> dict:
    return {'visited': ['left']}


def right(state: TrailState) -> dict:
    return {'visited': ['right']}


# Section 1: a node that returns a Command to go left...
def go_left(state: TrailState) -> Command[Literal['left']]:
    return Command(update={'visited': ['fork']}, goto='left')


# Section 2: a Command with a typo in goto.
def go_lfet(state: TrailState) -> Command[Literal['left']]:
    return Command(update={'visited': ['fork']}, goto='lfet')


def run(label: str, fork_node, with_edge_to_right: bool) -> None:
    """Build a small graph: START -> fork -> (left or right) -> END, and run it."""
    builder = StateGraph(TrailState)
    builder.add_node('fork', fork_node)
    builder.add_node(left)
    builder.add_node(right)
    builder.add_edge(START, 'fork')
    if with_edge_to_right:
        builder.add_edge('fork', 'right')

    builder.add_edge('left', END)
    builder.add_edge('right', END)
    print(f'{label}:', builder.compile().invoke({}))


if __name__ == '__main__':
    # Section 1: ...but there's ALSO a normal edge from fork to right.
    # Both run: the Command adds a path, it doesn't replace the edge.
    run('Section 1', go_left, with_edge_to_right=True)

    # Section 2: the typo is only a warning, even with the type hint.
    # The graph stops after fork.
    run('Section 2', go_lfet, with_edge_to_right=False)
