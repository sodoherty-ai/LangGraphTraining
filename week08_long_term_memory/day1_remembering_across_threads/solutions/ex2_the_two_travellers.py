"""Day 1, exercise 2: the two travellers.

Two travellers stop at the inn on their way through Lanternfell, again and
again. Each tells the innkeeper their usual order once, and from then on
the innkeeper remembers it, on every visit (every thread), but never
mixes up whose order is whose.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from dataclasses import dataclass
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

MAX_VISITS = 6


@dataclass
class Context:
    traveller: str


class VisitState(TypedDict):
    order: str  # what the traveller asks for, or '' to let the innkeeper choose
    reply: str


def traveller_namespace(traveller: str) -> tuple[str, ...]:
    """Return ('travellers', name), where name is the traveller's name in
    lower case with no spaces at either end, so 'Ada ' and 'ada' are the
    same traveller."""
    return ('travellers', traveller.strip().lower())


def serve(state: VisitState, runtime: Runtime[Context]) -> dict:
    """Serve the traveller in runtime.context.traveller, using runtime.store.

    Their usual order is saved under the key 'usual' in their namespace,
    as {'order': ...}.

    If state['order'] isn't empty, save it as their usual, and reply
        f'One {order}, coming right up.'
    If it's empty and they have a usual, reply
        f'Your usual {usual}, {traveller}?'
    If it's empty and there's no usual, reply
        f'What will it be, {traveller}?'"""
    traveller = runtime.context.traveller
    namespace = traveller_namespace(traveller)
    order = state['order']
    if order:
        runtime.store.put(namespace, 'usual', {'order': order})
        return {'reply': f'One {order}, coming right up.'}

    usual = runtime.store.get(namespace, 'usual')
    if usual:
        return {'reply': f'Your usual {usual.value["order"]}, {traveller}?'}

    return {'reply': f'What will it be, {traveller}?'}


def forget(store: BaseStore, traveller: str) -> None:
    """Delete the traveller's usual order from the store, if they have one.
    Deleting a key that isn't there does no harm."""
    store.delete(traveller_namespace(traveller), 'usual')


def build_graph(store: BaseStore) -> CompiledStateGraph:
    """START -> serve -> END, with context_schema=Context, compiled with
    an InMemorySaver() checkpointer and the store."""
    builder = StateGraph(VisitState, context_schema=Context)
    builder.add_node(serve)
    builder.add_edge(START, 'serve')
    builder.add_edge('serve', END)
    return builder.compile(checkpointer=InMemorySaver(), store=store)


def main() -> None:
    graph = build_graph(InMemoryStore())
    print('Each visit is a new thread. Try Ada, then Bram, then Ada again.')
    print('Leave the order empty to let the innkeeper suggest your usual.')
    print('Press Enter on an empty name to leave.\n')
    for visit in range(1, MAX_VISITS + 1):
        traveller = input('Who walks in? ').strip()
        if not traveller:
            break

        config = {'configurable': {'thread_id': f'visit-{visit}'}}
        order = input('Your order: ').strip()
        result = graph.invoke({'order': order}, config, context=Context(traveller=traveller))
        print(f'Innkeeper: {result["reply"]}\n')


if __name__ == '__main__':
    main()
