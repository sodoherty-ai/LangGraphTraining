"""Day 3 demo: every step of a potion, saved.

Run it from this day's folder. It doesn't need .env:
    uv run demos/potion_history.py

A checkpointer doesn't only keep the last save. It keeps one after every
step, and you can read them all, or start again from any of them. The
numbered comments match the lesson.
"""

import random
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class PotionState(TypedDict):
    steps: list[str]
    colour: str


def add_herbs(state: PotionState) -> dict:
    print('  (adding herbs)')
    return {'steps': state['steps'] + ['herbs']}


def heat(state: PotionState) -> dict:
    print('  (heating)')
    return {'steps': state['steps'] + ['heat']}


def bottle(state: PotionState) -> dict:
    print('  (bottling)')
    colour = random.choice(['green', 'violet', 'gold'])
    return {'steps': state['steps'] + ['bottle'], 'colour': colour}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(PotionState)
    builder.add_node(add_herbs)
    builder.add_node(heat)
    builder.add_node(bottle)
    builder.add_edge(START, 'add_herbs')
    builder.add_edge('add_herbs', 'heat')
    builder.add_edge('heat', 'bottle')
    builder.add_edge('bottle', END)
    return builder.compile(checkpointer=InMemorySaver())


if __name__ == '__main__':
    graph = build_graph()
    config = {'configurable': {'thread_id': 'potion'}}
    print('Brewing:')
    result = graph.invoke({'steps': []}, config)
    print('Colour:', result['colour'])

    # 1. get_state_history() gives every save on the thread, newest first.
    print('\nHistory:')
    for snapshot in graph.get_state_history(config):
        # 2. Each snapshot has the step number, the next node, and the values.
        step, next_nodes = snapshot.metadata['step'], str(snapshot.next)
        print(f'  step {step:>2}  next {next_nodes:<16} {snapshot.values}')

    # 3. Find the save from just before bottling.
    before_bottling = next(
        snapshot for snapshot in graph.get_state_history(config) if snapshot.next == ('bottle',)
    )

    # 4. Invoke with None and that save's config: carry on from there.
    print('\nBottling again:')
    result = graph.invoke(None, before_bottling.config)
    print('Colour:', result['colour'])
