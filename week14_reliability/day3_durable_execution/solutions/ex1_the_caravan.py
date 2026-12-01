"""Day 3, exercise 1: the caravan.

A caravan of traders crosses the hills to Grafholt, one stage a step.
Sometimes an axle breaks, and the run stops. The caravan's progress is
saved after every stage, so when the axle is mended it should carry on
from where it stopped, not set out again. Write travel(), which starts
a journey, or carries on one that stopped part way.

    START -> ford -> pass -> inn -> town -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_caravan.py
"""

import operator
from dataclasses import dataclass
from itertools import pairwise
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

STAGES = ['ford', 'pass', 'inn', 'town']


class AxleBroke(Exception):
    """An axle broke, and the run stopped."""


@dataclass
class Context:
    breaks_at: str  # the stage where an axle breaks, once, or '' for none
    stages_run: list[str]  # every stage that ran, for the tests


class CaravanState(TypedDict):
    reached: Annotated[list[str], operator.add]


def make_stage(stage: str):
    """Done for you. Make the node for one stage of the journey."""

    def travel_stage(state: CaravanState, runtime: Runtime[Context]) -> dict:
        runtime.context.stages_run.append(stage)
        if runtime.context.breaks_at == stage:
            runtime.context.breaks_at = ''
            print(f'  An axle breaks on the way to the {stage}!')
            raise AxleBroke(f'an axle broke on the way to the {stage}')

        print(f'  The caravan reaches the {stage}.')
        return {'reached': [stage]}

    return travel_stage


def build_graph() -> CompiledStateGraph:
    """Done for you. The stages in a line, saved after every step."""
    builder = StateGraph(CaravanState, context_schema=Context)
    for stage in STAGES:
        builder.add_node(stage, make_stage(stage))

    builder.add_edge(START, STAGES[0])
    for here, there in pairwise(STAGES):
        builder.add_edge(here, there)

    builder.add_edge(STAGES[-1], END)
    return builder.compile(checkpointer=InMemorySaver())


def travel(graph: CompiledStateGraph, thread_id: str, context: Context) -> dict:
    """Start the journey on this thread, or carry on one that stopped.

    1. Make the config: {'configurable': {'thread_id': thread_id}}
    2. saved = graph.get_state(config). If saved.next isn't empty, the
       journey stopped part way: print '  Carrying on from the last save.'
       and invoke the graph with None as the input, to resume.
    3. Otherwise, start it: invoke with {'reached': []}.

    Either way, pass the config, context=context and durability='sync',
    and return what invoke() returns."""
    config = {'configurable': {'thread_id': thread_id}}

    saved = graph.get_state(config)
    if saved.next:
        print('  Carrying on from the last save.')
        return graph.invoke(None, config, context=context, durability='sync')

    return graph.invoke({'reached': []}, config, context=context, durability='sync')


def main() -> None:
    graph = build_graph()
    context = Context(breaks_at='inn', stages_run=[])
    try:
        travel(graph, 'spring-caravan', context)
    except AxleBroke:
        print('  The axle is mended.')

    result = travel(graph, 'spring-caravan', context)
    print(f'Reached: {", ".join(result["reached"])}.')
    print(f'Stages travelled: {len(context.stages_run)}, counting the one that broke down.')


if __name__ == '__main__':
    main()
