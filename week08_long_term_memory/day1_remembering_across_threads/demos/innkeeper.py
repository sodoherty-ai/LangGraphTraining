"""Day 1 demo: the innkeeper.

Run it from this day's folder. It doesn't need .env:
    uv run demos/innkeeper.py

The innkeeper greets each guest and counts their visits. Every visit is
a new thread, so the checkpointer starts each one empty. The store is
shared by all of them, so the innkeeper still remembers. The numbered
comments match the lesson.
"""

from dataclasses import dataclass
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore


# 1. Who is visiting comes in the context, as in week 4. It's the same on
#    every thread, so it can pick out the guest's memories.
@dataclass
class Context:
    guest: str


class InnState(TypedDict):
    greeting: str


def greet(state: InnState, runtime: Runtime[Context]) -> dict:
    # 3. runtime.store is the store the graph was compiled with.
    namespace = ('guests', runtime.context.guest.lower())
    item = runtime.store.get(namespace, 'visits')
    visits = item.value['count'] + 1 if item else 1

    # 4. Nothing is saved to the store unless a node puts it there.
    runtime.store.put(namespace, 'visits', {'count': visits})
    if visits == 1:
        return {'greeting': f'Welcome to the Lantern Inn, {runtime.context.guest}!'}

    return {'greeting': f'Back again, {runtime.context.guest}? That makes {visits} visits.'}


def build_graph(store: BaseStore) -> CompiledStateGraph:
    builder = StateGraph(InnState, context_schema=Context)
    builder.add_node(greet)
    builder.add_edge(START, 'greet')
    builder.add_edge('greet', END)

    # 2. compile() takes a store as well as a checkpointer.
    return builder.compile(checkpointer=InMemorySaver(), store=store)


def visit(graph: CompiledStateGraph, guest: str, thread: str) -> None:
    config = {'configurable': {'thread_id': thread}}

    # 5. A new thread starts with nothing saved: the checkpointer can't help.
    saved = graph.get_state(config).values
    result = graph.invoke({'greeting': ''}, config, context=Context(guest=guest))
    print(f'{thread:<15} saved before: {saved}  ->  {result["greeting"]}')


def main() -> None:
    graph = build_graph(InMemoryStore())
    visit(graph, 'Ada', 'ada-monday')
    visit(graph, 'Ada', 'ada-tuesday')
    visit(graph, 'Bram', 'bram-tuesday')
    visit(graph, 'Ada', 'ada-friday')
    print('\nWhat the inn remembers:')
    for item in graph.store.search(('guests',)):
        print(' ', item.namespace, item.key, item.value)


if __name__ == '__main__':
    main()
