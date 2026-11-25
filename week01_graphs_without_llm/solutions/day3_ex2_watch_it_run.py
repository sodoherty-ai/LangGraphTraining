"""Day 3, exercise 2: watch a graph run. (Reference solution)"""

from langgraph.graph.state import CompiledStateGraph


def nodes_in_order(graph: CompiledStateGraph, inputs: dict) -> list[str]:
    names = []
    for update in graph.stream(inputs, stream_mode="updates"):
        names.extend(update.keys())
    return names


def changes_made_by(graph: CompiledStateGraph, inputs: dict, node_name: str) -> dict | None:
    for update in graph.stream(inputs, stream_mode="updates"):
        if node_name in update:
            return update[node_name]
    return None
