"""Day 4, exercise 1: the night watch. (Reference solution)

Every night, the captain musters the watch, and two patrols go out: the
gate watch and the wall watch. Each patrol is a subgraph. The captain
wants a log of every step, saying who did it. Your code streams the
whole night, and writes that log.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class WatchState(TypedDict):
    lanterns: int
    all_quiet: bool


def check_gate(state: WatchState) -> dict:
    """Done for you."""
    return {'all_quiet': True}


def light_lantern(state: WatchState) -> dict:
    """Done for you."""
    return {'lanterns': state['lanterns'] + 1}


def build_gate_watch() -> CompiledStateGraph:
    """Done for you. START -> check_gate -> light_lantern -> END"""
    builder = StateGraph(WatchState)
    builder.add_node(check_gate)
    builder.add_node(light_lantern)
    builder.add_edge(START, 'check_gate')
    builder.add_edge('check_gate', 'light_lantern')
    builder.add_edge('light_lantern', END)
    return builder.compile()


def walk_wall(state: WatchState) -> dict:
    """Done for you."""
    return {'lanterns': state['lanterns'] + 2}


def build_wall_watch() -> CompiledStateGraph:
    """Done for you. START -> walk_wall -> END"""
    builder = StateGraph(WatchState)
    builder.add_node(walk_wall)
    builder.add_edge(START, 'walk_wall')
    builder.add_edge('walk_wall', END)
    return builder.compile()


def muster(state: WatchState) -> dict:
    """Done for you."""
    return {'lanterns': 0}


def dismiss(state: WatchState) -> dict:
    """Done for you."""
    return {}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> muster -> gate_watch -> wall_watch -> dismiss -> END"""
    builder = StateGraph(WatchState)
    builder.add_node(muster)
    builder.add_node('gate_watch', build_gate_watch())
    builder.add_node('wall_watch', build_wall_watch())
    builder.add_node(dismiss)
    builder.add_edge(START, 'muster')
    builder.add_edge('muster', 'gate_watch')
    builder.add_edge('gate_watch', 'wall_watch')
    builder.add_edge('wall_watch', 'dismiss')
    builder.add_edge('dismiss', END)
    return builder.compile()


def who(namespace: tuple[str, ...]) -> str:
    """Who did a step, from the namespace of a stream part.

    An empty namespace, (), is the parent graph: return 'captain'.
    Otherwise the first part of the namespace is the subgraph's node name,
    a colon, and an id, like 'gate_watch:1f0c3a...'. Return the name,
    the bit before the colon."""
    if not namespace:
        return 'captain'

    return namespace[0].split(':')[0]


def night_log(graph: CompiledStateGraph, start: dict) -> list[str]:
    """Stream the night, and return a line for every step, in order.

    Stream the graph from start with stream_mode='updates',
    subgraphs=True and version='v2'. Each part's 'data' is a dict, with
    the name of the node that finished as its key. For each part, and
    each node name in its data, add a line:
        f'{who(part["ns"])}: {node}'
    Return the lines."""
    lines = []
    for part in graph.stream(start, stream_mode='updates', subgraphs=True, version='v2'):
        for node in part['data']:
            lines.append(f'{who(part["ns"])}: {node}')

    return lines


def main() -> None:
    for line in night_log(build_graph(), {'lanterns': 0, 'all_quiet': False}):
        print(line)


if __name__ == '__main__':
    main()
