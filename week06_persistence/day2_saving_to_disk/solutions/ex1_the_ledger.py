"""Day 2, exercise 1: the moneylender's ledger. (Reference solution)

Old Grist lends gold, and never forgets who owes him. His ledger is a
SQLite file, so the debts are still there after the program stops.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import operator
import sqlite3
from typing import Annotated, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

LEDGER_FILE = 'ledger.sqlite'
INTEREST = 1  # Grist adds one gold to every loan


class LedgerState(TypedDict):
    loan: int  # the gold lent this time
    owed: Annotated[int, operator.add]  # everything owed so far


def lend_gold(state: LedgerState) -> dict:
    """Done for you. Add the loan, plus Grist's interest, to what's owed."""
    return {'owed': state['loan'] + INTEREST}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(LedgerState)
    builder.add_node(lend_gold)
    builder.add_edge(START, 'lend_gold')
    builder.add_edge('lend_gold', END)
    return builder.compile(checkpointer=checkpointer)


def open_ledger(path: str) -> SqliteSaver:
    """Return a SqliteSaver that keeps its saves in the file at path.

    Connect with sqlite3.connect(path, check_same_thread=False), as in the
    demo, and hand the connection to SqliteSaver."""
    connection = sqlite3.connect(path, check_same_thread=False)
    return SqliteSaver(connection)


def lend(graph: CompiledStateGraph, borrower: str, loan: int) -> int:
    """Lend the borrower some gold, on their own thread (their name is the
    thread_id). Return everything they owe now."""
    result = graph.invoke({'loan': loan}, {'configurable': {'thread_id': borrower}})
    return result['owed']


if __name__ == '__main__':
    graph = build_graph(open_ledger(LEDGER_FILE))
    print('Tam owes', lend(graph, 'tam', 5), 'gold. Run me again, and it goes up.')
