"""Day 3 demo: the long road.

Run it from this day's folder, in four goes:
    uv run demos/the_long_road.py exit --power-cut
    uv run demos/the_long_road.py exit
    uv run demos/the_long_road.py sync --power-cut
    uv run demos/the_long_road.py sync

A traveller walks from town to town, one town a step. With --power-cut,
the power goes out on the way to the third town. Run it again without
--power-cut to see what was saved. The saves go in a file,
long_road.sqlite, with one journey for each durability mode. No model
is needed. The numbered comments match the lesson.
"""

import operator
import os
import sqlite3
import sys
import time
from dataclasses import dataclass
from itertools import pairwise
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

SAVE_FILE = 'long_road.sqlite'
TOWNS = ['Ashford', 'Birchwood', 'Carrow', 'Dunmore', 'Eastwick']
WALKING_SECONDS = 0.5
CUT_AT = 'Carrow'


@dataclass
class Context:
    power_cut: bool  # for this run only, so it isn't saved with the journey


class RoadState(TypedDict):
    visited: Annotated[list[str], operator.add]


def make_walk(town: str):
    """Make the node that walks to one town."""

    def walk(state: RoadState, runtime: Runtime[Context]) -> dict:
        print(f'  Walking to {town}...')
        time.sleep(WALKING_SECONDS)

        # 1. os._exit() stops Python at once, with no tidying up: a power cut.
        if town == CUT_AT and runtime.context.power_cut:
            print('  The power goes out!')
            os._exit(1)

        return {'visited': [town]}

    return walk


def build_graph(checkpointer: SqliteSaver) -> CompiledStateGraph:
    builder = StateGraph(RoadState, context_schema=Context)
    for town in TOWNS:
        builder.add_node(town, make_walk(town))

    builder.add_edge(START, TOWNS[0])

    # pairwise(['a', 'b', 'c']) gives ('a', 'b'), then ('b', 'c'): each town and the next.
    for here, there in pairwise(TOWNS):
        builder.add_edge(here, there)

    builder.add_edge(TOWNS[-1], END)
    return builder.compile(checkpointer=checkpointer)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else 'sync'
    context = Context(power_cut='--power-cut' in sys.argv)
    connection = sqlite3.connect(SAVE_FILE, check_same_thread=False)
    checkpointer = SqliteSaver(connection)
    graph = build_graph(checkpointer)
    config = {'configurable': {'thread_id': f'journey-{mode}'}}

    # 2. A saved run that stopped part way has nodes still to run.
    saved = graph.get_state(config)
    if saved.next:
        print(f'Carrying on from {saved.values["visited"]}, with durability={mode!r}.')

        # 3. Resume: invoke with None, and the same thread.
        result = graph.invoke(None, config, context=context, durability=mode)
    else:
        print(f'Setting out on a new journey, with durability={mode!r}.')
        result = graph.invoke({'visited': []}, config, context=context, durability=mode)

    print(f'Journey over: {", ".join(result["visited"])}.')

    # Forget this journey, so the demo can run again from the start.
    checkpointer.delete_thread(f'journey-{mode}')


if __name__ == '__main__':
    main()
