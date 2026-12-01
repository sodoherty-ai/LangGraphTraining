"""Day 3, exercise 2: the paymaster.

On payday, the paymaster of the Grafholt watch pays each guard their
wage from the town chest. Today the purse string snaps part way
through, and the run stops. When it carries on, the node runs again
from its start, so the guards paid before the snap must not be paid
twice. Write pay_wages(), with an idempotency key for each payment.

    START -> pay_wages -> END

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it:
    uv run exercises/ex2_the_paymaster.py
"""

from dataclasses import dataclass, field
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

WAGE = 10
GUARDS = ['Brin', 'Wren', 'Oskar', 'Hilde']


class PurseSnapped(Exception):
    """The purse string snapped, and the run stopped."""


@dataclass
class TownChest:
    """Done for you. The town's chest of gold, outside the graph. Every
    payment is written in its book, under a key."""

    book: dict[str, int] = field(default_factory=dict)  # key: amount
    snap_after: int = 0  # the purse snaps once, after this many payments (0 for never)

    def has_paid(self, key: str) -> bool:
        return key in self.book

    def pay(self, key: str, guard: str, amount: int) -> None:
        print(f'  Paid {guard} {amount} gold ({key}).')
        self.book[key] = amount
        if len(self.book) == self.snap_after:
            self.snap_after = 0
            print('  The purse string snaps!')
            raise PurseSnapped('the purse string snapped')

    def paid_out(self) -> int:
        return sum(self.book.values())


@dataclass
class Context:
    chest: TownChest


class PaydayState(TypedDict, total=False):
    guards: list[str]
    done: bool


def pay_wages(state: PaydayState, runtime: Runtime[Context]) -> dict:
    """Pay each guard in state['guards'] their WAGE, once.

    For each guard:
    1. Make a key from things that are the same however often this node
       runs: f'{thread_id}:{guard}', where thread_id is
       runtime.execution_info.thread_id. Each payday is its own thread.
    2. If runtime.context.chest.has_paid(key), print
           f'  {guard} was already paid.'
       and go on to the next guard.
    3. Otherwise, pay: runtime.context.chest.pay(key, guard, WAGE)

    Then return {'done': True}."""
    chest = runtime.context.chest
    thread_id = runtime.execution_info.thread_id

    for guard in state['guards']:
        key = f'{thread_id}:{guard}'
        if chest.has_paid(key):
            print(f'  {guard} was already paid.')
            continue

        chest.pay(key, guard, WAGE)

    return {'done': True}


def build_graph() -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(PaydayState, context_schema=Context)
    builder.add_node('pay_wages', pay_wages)
    builder.add_edge(START, 'pay_wages')
    builder.add_edge('pay_wages', END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph()
    chest = TownChest(snap_after=2)
    config = {'configurable': {'thread_id': 'payday-1'}}
    try:
        graph.invoke({'guards': GUARDS}, config, context=Context(chest))
    except PurseSnapped:
        print('  A new purse string, and the paymaster carries on.')
        graph.invoke(None, config, context=Context(chest))

    print(f'Paid out: {chest.paid_out()} gold, for {len(GUARDS)} guards.')


if __name__ == '__main__':
    main()
