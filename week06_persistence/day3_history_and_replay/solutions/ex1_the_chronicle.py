"""Day 3, exercise 1: the chronicle. (Reference solution)

The town chronicler writes down every place the hero passes on the march
to the Watchtower. The checkpointer already saved them all: read them back
from the history.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class MarchState(TypedDict):
    place: str


def take_the_road(state: MarchState) -> dict:
    return {'place': 'the Old Road'}


def cross_the_bridge(state: MarchState) -> dict:
    return {'place': 'the Stone Bridge'}


def reach_the_tower(state: MarchState) -> dict:
    return {'place': 'the Watchtower'}


def build_graph() -> CompiledStateGraph:
    """Done for you. A three-step march, with a checkpointer."""
    builder = StateGraph(MarchState)
    builder.add_node(take_the_road)
    builder.add_node(cross_the_bridge)
    builder.add_node(reach_the_tower)
    builder.add_edge(START, 'take_the_road')
    builder.add_edge('take_the_road', 'cross_the_bridge')
    builder.add_edge('cross_the_bridge', 'reach_the_tower')
    builder.add_edge('reach_the_tower', END)
    return builder.compile(checkpointer=InMemorySaver())


def chronicle(graph: CompiledStateGraph, config: dict) -> list[str]:
    """Return the place in every save on the thread, oldest first.

    graph.get_state_history(config) gives the saves newest first, so turn
    the list round. The very first save, from before the input arrived,
    has no place at all: skip any save whose values have no 'place'."""
    history = reversed(list(graph.get_state_history(config)))
    return [snapshot.values['place'] for snapshot in history if 'place' in snapshot.values]


def place_at_step(graph: CompiledStateGraph, config: dict, step: int) -> str:
    """Return the place in the save whose step number is step. Each
    snapshot's step number is snapshot.metadata['step']."""
    for snapshot in graph.get_state_history(config):
        if snapshot.metadata['step'] == step:
            return snapshot.values['place']

    raise ValueError(f'There is no step {step}.')


if __name__ == '__main__':
    graph = build_graph()
    config = {'configurable': {'thread_id': 'march'}}
    graph.invoke({'place': 'Lanternfell'}, config)
    print('The chronicle:', chronicle(graph, config))
    print('At step 1:', place_at_step(graph, config, 1))
