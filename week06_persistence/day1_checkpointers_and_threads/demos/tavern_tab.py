"""Day 1 demo: a tab at the Sleeping Fox.

Run it from this day's folder. It doesn't need .env:
    uv run demos/tavern_tab.py

A checkpointer saves the graph's state after every step, so the next
invoke carries on where the last one finished. Each customer gets their
own thread, so their tabs never mix. The numbered comments match the
lesson.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TabState(TypedDict):
    order: str  # what the customer asks for now
    tab: Annotated[list[str], operator.add]  # everything they've had


def serve(state: TabState) -> dict:
    return {'tab': [state['order']]}


def build_graph(checkpointer: BaseCheckpointSaver | None = None) -> CompiledStateGraph:
    builder = StateGraph(TabState)
    builder.add_node(serve)
    builder.add_edge(START, 'serve')
    builder.add_edge('serve', END)

    # 2. Pass a checkpointer when you compile.
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    # 1. Without a checkpointer, every invoke starts from nothing.
    forgetful = build_graph()
    forgetful.invoke({'order': 'ale'})
    result = forgetful.invoke({'order': 'pie'})
    print('No checkpointer:', result['tab'])

    # 2. With one, the graph saves its state, and the next invoke carries on.
    graph = build_graph(InMemorySaver())

    # 3. Each thread is a separate saved state. You choose its id.
    tam = {'configurable': {'thread_id': 'tam'}}
    mara = {'configurable': {'thread_id': 'mara'}}
    graph.invoke({'order': 'ale'}, tam)
    graph.invoke({'order': 'stew'}, mara)
    result = graph.invoke({'order': 'pie'}, tam)
    print("Tam's tab:     ", result['tab'])

    # 4. get_state() reads a thread's saved state, without running anything.
    print("Mara's tab:    ", graph.get_state(mara).values['tab'])
    print('A new thread:  ', graph.get_state({'configurable': {'thread_id': 'bram'}}).values)

    # 5. With a checkpointer, every invoke needs a thread_id.
    try:
        graph.invoke({'order': 'ale'})
    except ValueError as error:
        print('No thread_id:  ', error)
