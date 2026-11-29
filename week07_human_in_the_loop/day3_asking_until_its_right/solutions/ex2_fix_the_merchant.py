"""Day 3, exercise 2: fix the merchant. (Reference solution)

The merchant's old graph took the customer's coins, then asked if they
wanted the sword. Every resume ran the node again, so every customer
paid twice, even the ones who said no. Rebuild it so the coins are only
taken once, and only after a yes.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import Literal, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

PRICE = 30
# The merchant's money box. Every payment taken is added here. It lives
# outside the graph, like a real payment would, so a payment taken twice
# shows up twice.
MONEY_BOX: list[int] = []


class SaleState(TypedDict):
    customer: str
    outcome: str


def old_sell(state: SaleState) -> dict:
    """Done for you. The merchant's old node, with the bug. Don't use it."""
    MONEY_BOX.append(PRICE)
    answer = interrupt(f'A fine sword, {PRICE} gold. Will you buy it?')
    if answer == 'yes':
        return {'outcome': f'{state['customer']} buys the sword.'}

    return {'outcome': f'{state['customer']} walks away.'}


def confirm(state: SaleState) -> Command[Literal['take_payment', 'walk_away']]:
    """Ask f'A fine sword, {PRICE} gold. Will you buy it?' with interrupt().
    Take no payment here. If the answer is 'yes', go to 'take_payment'.
    Otherwise go to 'walk_away'."""
    answer = interrupt(f'A fine sword, {PRICE} gold. Will you buy it?')
    if answer == 'yes':
        return Command(goto='take_payment')

    return Command(goto='walk_away')


def take_payment(state: SaleState) -> dict:
    """Add PRICE to MONEY_BOX, and set the outcome to
    '<customer> buys the sword.'"""
    MONEY_BOX.append(PRICE)
    return {'outcome': f'{state['customer']} buys the sword.'}


def walk_away(state: SaleState) -> dict:
    """Done for you."""
    return {'outcome': f'{state['customer']} walks away.'}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> confirm, which chooses take_payment or
    walk_away, and both go to END."""
    builder = StateGraph(SaleState)
    builder.add_node(confirm)
    builder.add_node(take_payment)
    builder.add_node(walk_away)
    builder.add_edge(START, 'confirm')
    builder.add_edge('take_payment', END)
    builder.add_edge('walk_away', END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    for customer, answer in [('Ada', 'yes'), ('Bram', 'no')]:
        config = {'configurable': {'thread_id': customer}}
        graph.invoke({'customer': customer, 'outcome': ''}, config)
        print(graph.invoke(Command(resume=answer), config)['outcome'])
    print('Money box:', MONEY_BOX)
