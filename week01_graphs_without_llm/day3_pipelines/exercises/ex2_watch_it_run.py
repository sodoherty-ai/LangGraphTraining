"""Day 3, exercise 2: watch a graph run.

invoke() only shows you the end result. When something goes wrong in
the middle, you need to see each step. That's what stream() is for.

Write two small helper functions. You'll reuse ideas from them in every
week of this course.

nodes_in_order(graph, inputs)
    Run the graph with stream_mode='updates' and return a list of the
    node names, in the order they ran.

        nodes_in_order(order_graph, {'items': [1.0]})
        -> ['add_up', 'apply_tax', 'finalise']

changes_made_by(graph, inputs, node_name)
    Run the graph with stream_mode='updates' and return the dict that the
    named node returned. If that node never ran, return None. (If it ran
    but changed nothing, stream() already gives you None for it, so you
    return None then too.)

        changes_made_by(order_graph, {'items': [1.0]}, 'apply_tax')
        -> {'tax': 0.23}

Hint: each item that stream(..., stream_mode='updates') yields is a dict
with ONE key (the node name) whose value is what that node returned.
Print a few to see for yourself before you write any code.

Check your work (from this day's folder)
----------------------------------------
    uv run pytest -k ex2
"""

from langgraph.graph.state import CompiledStateGraph


def nodes_in_order(graph: CompiledStateGraph, inputs: dict) -> list[str]:
    # TODO
    raise NotImplementedError


def changes_made_by(graph: CompiledStateGraph, inputs: dict, node_name: str) -> dict | None:
    # TODO
    raise NotImplementedError
