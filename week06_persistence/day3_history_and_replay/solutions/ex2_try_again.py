"""Day 3, exercise 2: try the lock again. (Reference solution)

A thief sneaks into the vault, tries the lock, and counts the loot. If
the lock won't open, there's no need to sneak in again: go back to the
save from just before picking the lock, and try from there.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import random
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

NODES_RUN: list[str] = []  # each node adds its name here, so you can see what ran


class VaultState(TypedDict):
    inside: bool
    lock_open: bool
    loot: int


def sneak_in(state: VaultState) -> dict:
    NODES_RUN.append('sneak_in')
    return {'inside': True}


def pick_lock(state: VaultState) -> dict:
    NODES_RUN.append('pick_lock')
    return {'lock_open': random.random() < 0.5}


def count_loot(state: VaultState) -> dict:
    NODES_RUN.append('count_loot')
    return {'loot': 50 if state['lock_open'] else 0}


def build_graph() -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(VaultState)
    builder.add_node(sneak_in)
    builder.add_node(pick_lock)
    builder.add_node(count_loot)
    builder.add_edge(START, 'sneak_in')
    builder.add_edge('sneak_in', 'pick_lock')
    builder.add_edge('pick_lock', 'count_loot')
    builder.add_edge('count_loot', END)
    return builder.compile(checkpointer=InMemorySaver())


def save_before(graph: CompiledStateGraph, config: dict, node: str) -> dict:
    """Return the config of the newest save whose next node is node.

    A snapshot's .next is a tuple of the nodes that run next, like
    ('pick_lock',). Its .config is what you pass to go back to it."""
    for snapshot in graph.get_state_history(config):
        if snapshot.next == (node,):
            return snapshot.config

    raise ValueError(f'No save is waiting to run {node}.')


def try_again(graph: CompiledStateGraph, config: dict, node: str) -> dict:
    """Go back to the save from just before node, and run the graph on
    from there. Return the final state.

    Invoke with None as the input, and the config from save_before()."""
    return graph.invoke(None, save_before(graph, config, node))


if __name__ == '__main__':
    graph = build_graph()
    config = {'configurable': {'thread_id': 'heist'}}
    result = graph.invoke({'inside': False, 'lock_open': False, 'loot': 0}, config)
    for attempt in range(5):
        if result['lock_open']:
            break
        print('The lock holds. Trying again...')
        result = try_again(graph, config, 'pick_lock')
    print('Loot:', result['loot'])
    print('Nodes run:', NODES_RUN)
