"""Day 4 demo: four mistakes everyone makes, and what you see.

Run it from this day's folder:
    uv run demos/gotchas.py

The nodes with each mistake are first, under a numbered comment. The
block at the bottom builds a graph with each one and runs it, under the
same numbers.
"""

from typing import TypedDict

from langgraph.errors import InvalidUpdateError
from langgraph.graph import END, START, StateGraph


class State(TypedDict, total=False):
    count: int
    notes: list[str]


def build(*nodes, edges) -> StateGraph:
    """Add the given node functions and edges to a new builder."""
    builder = StateGraph(State)
    for node in nodes:
        builder.add_node(node.__name__, node)

    for from_node, to_node in edges:
        builder.add_edge(from_node, to_node)

    return builder


# 1. Returning something that is not a dict. Fails loudly at run time.
def returns_string(state: State):
    return 'done'


# 2. Typo in an edge. Fails at compile time, which is good.
def step(state: State):
    return {'count': state['count'] + 1}


# 3. Writing a key that isn't in the state schema. NO ERROR: it is
#    silently dropped. This one bites hard.
def writes_unknown_key(state: State):
    return {'cout': state['count'] + 1}


# 4. Lists are overwritten, not appended. Each node's return value
#    REPLACES the old value for that key. Week 2 fixes this with reducers.
def note_a(state: State):
    return {'notes': ['a ran']}


def note_b(state: State):
    return {'notes': ['b ran']}


if __name__ == '__main__':
    # 1. The error comes from invoke(), when the node runs.
    print('--- 1. node returns a string')
    edges = [(START, 'returns_string'), ('returns_string', END)]
    graph = build(returns_string, edges=edges).compile()
    try:
        graph.invoke({'count': 0})
    except InvalidUpdateError as error:
        print('InvalidUpdateError:', str(error).splitlines()[0])

    # 2. The error comes from compile(), before anything runs.
    print('\n--- 2. edge to a node that does not exist')
    try:
        build(step, edges=[(START, 'step'), ('step', 'stpe')]).compile()
    except ValueError as error:
        print('ValueError:', str(error).splitlines()[0])

    # 3. No error at all. The 'cout' key just disappears.
    print('\n--- 3. node writes a key that is not in the schema (silently dropped!)')
    graph = build(writes_unknown_key, edges=[(START, 'writes_unknown_key')]).compile()
    print('result:', graph.invoke({'count': 0}))

    # 4. No error either. Only the last write survives.
    print('\n--- 4. two nodes write to the same list (last write wins)')
    edges = [(START, 'note_a'), ('note_a', 'note_b'), ('note_b', END)]
    graph = build(note_a, note_b, edges=edges).compile()
    print('result:', graph.invoke({'notes': []}))
