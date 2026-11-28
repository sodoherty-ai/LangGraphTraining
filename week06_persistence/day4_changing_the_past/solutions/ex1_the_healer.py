"""Day 4, exercise 1: the healer. (Reference solution)

A wandering healer can change a hero's saved state: top up their HP, or
set up a brand new hero at the camp, ready to march, without playing the
steps before.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

POTION_HP = 5


class HeroState(TypedDict):
    hp: Annotated[int, operator.add]
    place: str


def make_camp(state: HeroState) -> dict:
    return {'place': 'the camp'}


def march(state: HeroState) -> dict:
    return {'hp': -3, 'place': 'the Watchtower'}  # a long, tiring march


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> make_camp -> march -> END."""
    builder = StateGraph(HeroState)
    builder.add_node(make_camp)
    builder.add_node(march)
    builder.add_edge(START, 'make_camp')
    builder.add_edge('make_camp', 'march')
    builder.add_edge('march', END)
    return builder.compile(checkpointer=InMemorySaver())


def give_potion(graph: CompiledStateGraph, config: dict) -> int:
    """Add POTION_HP to the hero's hp in the newest save, with
    graph.update_state(). hp has a reducer that adds, so send only the
    extra HP. Return the hero's hp afterwards."""
    graph.update_state(config, {'hp': POTION_HP})
    return graph.get_state(config).values['hp']


def start_at_camp(graph: CompiledStateGraph, config: dict, hp: int) -> None:
    """Set up a new hero on the thread, already at 'the camp' with this
    much hp, as if make_camp had just run.

    Pass as_node='make_camp' to update_state(), so the next node is march."""
    graph.update_state(config, {'hp': hp, 'place': 'the camp'}, as_node='make_camp')


if __name__ == '__main__':
    graph = build_graph()
    tam = {'configurable': {'thread_id': 'tam'}}
    graph.invoke({'hp': 10}, tam)
    print('Tam after a potion:', give_potion(graph, tam), 'HP')

    mara = {'configurable': {'thread_id': 'mara'}}
    start_at_camp(graph, mara, 20)
    print('Mara waits at the camp. Next:', graph.get_state(mara).next)
    print('Mara marches:', graph.invoke(None, mara))
