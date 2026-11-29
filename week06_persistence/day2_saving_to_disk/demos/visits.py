"""Day 2 demo: the innkeeper never forgets a face.

Run it from this day's folder, two or three times. It doesn't need .env:
    uv run demos/visits.py

The saves go in a file, visits.sqlite, so they're still there the next
time you run it. Delete the file to start again. The numbered comments
match the lesson.
"""

import operator
import sqlite3
from typing import Annotated, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

SAVE_FILE = 'visits.sqlite'


class VisitState(TypedDict):
    visits: Annotated[int, operator.add]  # how many times they've been in
    greeting: str


def greet(state: VisitState) -> dict:
    if state['visits'] == 1:
        return {'greeting': 'Welcome, stranger.'}

    return {'greeting': f'Welcome back! That makes {state['visits']} visits.'}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    builder = StateGraph(VisitState)
    builder.add_node(greet)
    builder.add_edge(START, 'greet')
    builder.add_edge('greet', END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    # 1. Open (or create) the file, and hand the connection to a SqliteSaver.
    connection = sqlite3.connect(SAVE_FILE, check_same_thread=False)
    checkpointer = SqliteSaver(connection)

    # 2. The graph doesn't know or care where its saves go.
    graph = build_graph(checkpointer)
    result = graph.invoke({'visits': 1}, {'configurable': {'thread_id': 'tam'}})
    print('Innkeeper:', result['greeting'])

    # 3. The checkpointer can list every save, from every thread.
    threads = {save.config['configurable']['thread_id'] for save in checkpointer.list(None)}
    print('Threads in the file:', sorted(threads))
