"""Day 1, exercise 2: the night watch.

Each night a watchman walks Grafholt's walls, checks the gate and rings
the bell. Some nights the gate's lock sticks, and some nights the bell
rope snaps. The captain wants a report each morning: which step was
slowest, and what went wrong. Label each watch with the watchman's
name, then read the saved traces back and write the report.

    START -> walk_walls -> check_gate (retried) -> ring_bell -> END
                                         ring_bell's error handler -/

No model needed. Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it:
    uv run exercises/ex2_the_night_watch.py
"""

import time
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

from langgraph.errors import NodeError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import RetryPolicy

from grafholt.tracing import Tracer, load_traces

LOGBOOK = 'logbook.jsonl'
WALK_SECONDS = 0.5
GATE_SECONDS = 0.2
STIFF_GATE_SECONDS = 0.8


class StuckLock(Exception):
    """The gate's lock sticks. Try again and it usually turns."""


class SnappedRope(Exception):
    """The bell rope snaps. No use pulling it again."""


@dataclass
class Night:
    """Done for you. What goes wrong tonight."""

    sticky_lock: int = 0  # how many times the lock sticks before it turns
    stiff_gate: bool = False  # the gate takes longer to open
    rope_snaps: bool = False


class WatchState(TypedDict, total=False):
    log: list[str]


def walk_walls(state: WatchState, runtime) -> dict:
    """Done for you."""
    time.sleep(WALK_SECONDS)
    return {'log': state['log'] + ['walked the walls']}


def check_gate(state: WatchState, runtime) -> dict:
    """Done for you."""
    night = runtime.context
    if night.sticky_lock:
        night.sticky_lock -= 1
        raise StuckLock('the lock sticks')

    time.sleep(STIFF_GATE_SECONDS if night.stiff_gate else GATE_SECONDS)
    return {'log': state['log'] + ['checked the gate']}


def ring_bell(state: WatchState, runtime) -> dict:
    """Done for you."""
    if runtime.context.rope_snaps:
        raise SnappedRope('the bell rope snaps')

    return {'log': state['log'] + ['rang the bell']}


def shout_instead(state: WatchState, error: NodeError) -> dict:
    """Done for you. ring_bell's error handler."""
    return {'log': state['log'] + ['shouted "All is well!" instead']}


def build_graph() -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(WatchState, context_schema=Night)
    builder.add_node(walk_walls)
    builder.add_node(check_gate, retry_policy=RetryPolicy(retry_on=StuckLock, initial_interval=0.1))
    builder.add_node(ring_bell, error_handler=shout_instead)
    builder.add_edge(START, 'walk_walls')
    builder.add_edge('walk_walls', 'check_gate')
    builder.add_edge('check_gate', 'ring_bell')
    builder.add_edge('ring_bell', END)
    return builder.compile()


def watch_config(tracer: Tracer, watchman: str) -> dict:
    """The config for one night's watch. Return a dict with:
    'callbacks': a list holding the tracer
    'run_name': 'night watch'
    'metadata': {'watchman': watchman}"""
    return {'callbacks': [tracer], 'run_name': 'night watch', 'metadata': {'watchman': watchman}}


def slowest_step(record: dict) -> dict:
    """The slowest node in one saved watch. record is one line of the
    logbook, as load_traces() reads it back, and record['spans'] is a
    list of dicts, one for each span.

    Look only at the spans whose 'kind' is 'node', and return the one
    with the most 'seconds'. Tip: max(spans, key=...) with a small
    function that returns a span's 'seconds'."""
    nodes = [span for span in record['spans'] if span['kind'] == 'node']
    return max(nodes, key=seconds_taken)


def seconds_taken(span: dict) -> float:
    """Done for you. How long a saved span took, for max() to compare."""
    return span['seconds']


def failed_steps(record: dict) -> list[str]:
    """What went wrong in one saved watch, in the order it happened.
    For each span in record['spans'] with an 'error' that isn't empty,
    add f'{span["name"]}: {span["error"]}' to the list."""
    return [f'{span["name"]}: {span["error"]}' for span in record['spans'] if span['error']]


def main() -> None:
    graph = build_graph()
    tracer = Tracer()
    nights = [('Brin', Night(sticky_lock=1, stiff_gate=True, rope_snaps=True)), ('Wren', Night())]
    for watchman, night in nights:
        graph.invoke({'log': []}, watch_config(tracer, watchman), context=night)

    # save() adds to the end of the file, so start a fresh logbook each time.
    # Path.unlink() deletes a file, and missing_ok=True means no error if it isn't there.
    Path(LOGBOOK).unlink(missing_ok=True)
    tracer.save(LOGBOOK)

    # The captain reads the logbook the next morning, without the tracer.
    for record in load_traces(LOGBOOK):
        slowest = slowest_step(record)
        print(f"{record['metadata']['watchman']}'s watch, {record['seconds']:.1f}s:")
        print(f'  Slowest step: {slowest["name"]}, {slowest["seconds"]:.1f}s')
        for failure in failed_steps(record) or ['nothing']:
            print(f'  Went wrong: {failure}')


if __name__ == '__main__':
    main()
