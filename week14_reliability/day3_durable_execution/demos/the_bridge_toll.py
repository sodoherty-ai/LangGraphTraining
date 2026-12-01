"""Day 3 demo: the bridge toll.

Run it from this day's folder:
    uv run demos/the_bridge_toll.py

A carter pays the toll at the bridge, and the cart overturns before
the run is saved. The run carries on from its last save, and pays
again. Then the same journey with an idempotency key, and the toll is
paid once. No model is needed. The numbered comments match the lesson.
"""

from dataclasses import dataclass, field
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

TOLL = 5


class CartOverturned(Exception):
    """The cart tipped over: the run stops part way through a node."""


@dataclass
class TollBook:
    """The bridge keeper's book. It's outside the graph, like a bank or a
    database, so nothing LangGraph does can undo a payment in it."""

    payments: dict[str, int] = field(default_factory=dict)  # key: amount
    overturn: bool = True  # the cart tips over once, after paying

    def pay(self, key: str, amount: int) -> None:
        self.payments[key] = amount

    def total(self) -> int:
        return sum(self.payments.values())


@dataclass
class Context:
    book: TollBook
    use_key: bool


class CartState(TypedDict, total=False):
    carter: str
    crossed: bool


def cross_bridge(state: CartState, runtime: Runtime[Context]) -> dict:
    book = runtime.context.book

    # 2. A key made from things that are the same on every try: the thread and the job.
    if runtime.context.use_key:
        key = f'{runtime.execution_info.thread_id}:bridge toll'
    else:
        key = f'payment {len(book.payments) + 1}'

    # 3. Check first: if this key was already paid, don't pay again.
    if key in book.payments:
        print(f'  Already paid ({key}). On we go.')
    else:
        print(f'  {state["carter"]} pays the toll ({key}): {TOLL} gold.')
        book.pay(key, TOLL)

    # 1. The run stops after the payment, but before this node's update is saved.
    if book.overturn:
        book.overturn = False
        print('  The cart overturns!')
        raise CartOverturned('the cart overturned on the bridge')

    return {'crossed': True}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(CartState, context_schema=Context)
    builder.add_node('cross_bridge', cross_bridge)
    builder.add_edge(START, 'cross_bridge')
    builder.add_edge('cross_bridge', END)
    return builder.compile(checkpointer=InMemorySaver())


def journey(use_key: bool, thread_id: str) -> None:
    graph = build_graph()
    book = TollBook()
    context = Context(book=book, use_key=use_key)
    config = {'configurable': {'thread_id': thread_id}}
    try:
        graph.invoke({'carter': 'Brin'}, config, context=context)
    except CartOverturned:
        print('  Righting the cart, and carrying on from the last save...')
        graph.invoke(None, config, context=context)

    print(f'  The toll book: {book.total()} gold paid in all.\n')


def main() -> None:
    print('Without a key:')
    journey(use_key=False, thread_id='brin-monday')

    print('With an idempotency key:')
    journey(use_key=True, thread_id='brin-tuesday')


if __name__ == '__main__':
    main()
