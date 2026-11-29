"""Day 3, exercise 2: watch a graph run. (Reference solution)

invoke() only shows you the end result. When something goes wrong in the
middle, you need to see each step. Write two small helpers built on
stream(). Each one has its instructions.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from langgraph.graph.state import CompiledStateGraph


def nodes_in_order(graph: CompiledStateGraph, inputs: dict) -> list[str]:
    """Run the graph with stream_mode='updates' and return a list of the
    node names, in the order they ran.

        nodes_in_order(order_graph, {'items': [1.0]})
        -> ['add_up', 'apply_tax', 'finalise']

    Each item that stream(..., stream_mode='updates') yields is a dict with
    ONE key (the node name) whose value is what that node returned.
    """
    names = []
    for update in graph.stream(inputs, stream_mode='updates'):
        names.extend(update.keys())

    return names


def changes_made_by(graph: CompiledStateGraph, inputs: dict, node_name: str) -> dict | None:
    """Run the graph with stream_mode='updates' and return the dict that
    the named node returned.

        changes_made_by(order_graph, {'items': [1.0]}, 'apply_tax')
        -> {'tax': 0.23}

    If that node never ran, return None. (If it ran but changed nothing,
    stream() already gives you None for it, so you return None then too.)
    """
    for update in graph.stream(inputs, stream_mode='updates'):
        if node_name in update:
            return update[node_name]

    return None
