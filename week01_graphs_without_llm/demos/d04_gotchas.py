"""Demo 4: four mistakes everyone makes in week 1, and what you see.

Run it:
    uv run python week01_graphs_without_llm/demos/d04_gotchas.py
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict, total=False):
    count: int
    notes: list[str]


def build(*nodes, edges):
    builder = StateGraph(State)
    for fn in nodes:
        builder.add_node(fn.__name__, fn)
    for a, b in edges:
        builder.add_edge(a, b)
    return builder


def show(title, fn):
    print(f"\n--- {title}")
    try:
        print("result:", fn())
    except Exception as exc:  # noqa: BLE001 - we want to print anything
        first_line = str(exc).splitlines()[0]
        print(f"{type(exc).__name__}: {first_line}")


# 1. Returning something that is not a dict. Fails loudly at run time.
def returns_string(state: State):
    return "done"


show(
    "1. node returns a string",
    lambda: build(returns_string, edges=[(START, "returns_string"), ("returns_string", END)])
    .compile()
    .invoke({"count": 0}),
)


# 2. Typo in an edge. Fails at compile time, which is good.
def step(state: State):
    return {"count": state["count"] + 1}


show(
    "2. edge to a node that doesn't exist",
    lambda: build(step, edges=[(START, "step"), ("step", "stpe")]).compile(),
)


# 3. Writing a key that isn't in the state schema. NO ERROR: it is
#    silently dropped. This one bites hard.
def writes_unknown_key(state: State):
    return {"cout": state["count"] + 1}


show(
    "3. node writes a key that isn't in the schema (silently dropped!)",
    lambda: build(writes_unknown_key, edges=[(START, "writes_unknown_key")])
    .compile()
    .invoke({"count": 0}),
)


# 4. Lists are overwritten, not appended. Each node's return value
#    REPLACES the old value for that key. Week 2 fixes this with reducers.
def note_a(state: State):
    return {"notes": ["a ran"]}


def note_b(state: State):
    return {"notes": ["b ran"]}


show(
    "4. two nodes write to the same list (last write wins)",
    lambda: build(note_a, note_b, edges=[(START, "note_a"), ("note_a", "note_b"), ("note_b", END)])
    .compile()
    .invoke({"notes": []}),
)
