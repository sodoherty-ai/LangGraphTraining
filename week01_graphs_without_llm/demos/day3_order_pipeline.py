"""Day 3 demo: a multi-step pipeline, and watching it run step by step.

Run it:
    uv run python week01_graphs_without_llm/demos/day3_order_pipeline.py
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class OrderState(TypedDict, total=False):
    # total=False means callers don't have to supply every key up front.
    # Nodes fill the rest in as the graph runs.
    items: list[float]
    subtotal: float
    tax: float
    total: float


TAX_RATE = 0.23


def add_up(state: OrderState) -> dict:
    return {"subtotal": round(sum(state["items"]), 2)}


def apply_tax(state: OrderState) -> dict:
    return {"tax": round(state["subtotal"] * TAX_RATE, 2)}


def finalise(state: OrderState) -> dict:
    return {"total": round(state["subtotal"] + state["tax"], 2)}


builder = StateGraph(OrderState)
builder.add_node("add_up", add_up)
builder.add_node("apply_tax", apply_tax)
builder.add_node("finalise", finalise)
builder.add_edge(START, "add_up")
builder.add_edge("add_up", "apply_tax")
builder.add_edge("apply_tax", "finalise")
builder.add_edge("finalise", END)
graph = builder.compile()


# The same graph, built with add_sequence. Node names come from the
# function names. Use whichever reads better for the graph in front of you.
seq_builder = StateGraph(OrderState)
seq_builder.add_sequence([add_up, apply_tax, finalise])
seq_builder.add_edge(START, "add_up")
seq_builder.add_edge("finalise", END)
seq_graph = seq_builder.compile()


if __name__ == "__main__":
    order = {"items": [10.0, 24.5, 3.25]}

    print("invoke() returns the final state:")
    print(" ", graph.invoke(order))

    print("\nstream(stream_mode='updates') shows what each node changed:")
    for update in graph.stream(order, stream_mode="updates"):
        print(" ", update)

    print("\nstream(stream_mode='values') shows the full state after each step:")
    for snapshot in graph.stream(order, stream_mode="values"):
        print(" ", snapshot)

    assert seq_graph.invoke(order) == graph.invoke(order)
    print("\nadd_sequence version gives the same answer.")
