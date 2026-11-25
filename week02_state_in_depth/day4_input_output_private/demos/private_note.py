"""Day 4 demo: private state.

Run it from this day's folder:
    uv run demos/private_note.py

A guard picks today's password and passes it to the door, which opens
for anyone who knows it. The password is private: it goes from one node
to the next without ever being part of the graph's state.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


# 1. The graph's state. There's no password in it.
class DoorState(TypedDict, total=False):
    visitor: str
    door: str


# 2. A private note: a separate TypedDict that only two nodes use.
class GuardNote(TypedDict):
    password: str


# 3. The guard reads the normal state and returns a key from the note.
def guard(state: DoorState) -> dict:
    return {'password': 'swordfish'}


# 4. The door says it takes a GuardNote. That type hint is what tells
#    LangGraph to create the private 'password' key. The door sees ONLY
#    the note, not the visitor.
def door(state: GuardNote) -> dict:
    return {'door': f'opens to the word {state['password']!r}'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(DoorState)
    builder.add_sequence([guard, door])
    builder.add_edge(START, 'guard')
    builder.add_edge('door', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()

    # 5. The password never shows up in the result.
    print('Result:', graph.invoke({'visitor': 'Ada'}))

    # 6. And a caller can't pass one in. This one is ignored.
    print('Sneaky:', graph.invoke({'visitor': 'Bo', 'password': 'let me in'}))
