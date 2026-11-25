"""Day 1, exercise 2: double trouble.

A short trip into a cave. Both keys have reducers, but two of the three
nodes were written the week 1 way, so the journal repeats itself and the
XP is far too high. Run this file to see it, then fix the broken nodes.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TripState(TypedDict, total=False):
    journal: Annotated[list[str], operator.add]
    xp: Annotated[int, operator.add]


def enter_cave(state: TripState) -> dict:
    """Add 'You enter the cave.' to the journal and earn 10 XP.

    Return only the new journal line and only the XP earned. The reducers
    do the adding. Look at fight_bat() below: it's already right.
    """
    return {
        'journal': state['journal'] + ['You enter the cave.'],
        'xp': state['xp'] + 10,
    }


def fight_bat(state: TripState) -> dict:
    return {'journal': ['You fight a bat and win.'], 'xp': 20}


def leave_cave(state: TripState) -> dict:
    """Add 'You leave the cave.' to the journal and earn 5 XP.

    When both nodes are fixed, starting from
        {'journal': ['You wake up.'], 'xp': 100}
    the graph ends with four journal lines and 135 XP.
    """
    return {
        'journal': state['journal'] + ['You leave the cave.'],
        'xp': state['xp'] + 5,
    }


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(TripState)
    builder.add_sequence([enter_cave, fight_bat, leave_cave])
    builder.add_edge(START, 'enter_cave')
    builder.add_edge('leave_cave', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'journal': ['You wake up.'], 'xp': 100}))
