"""Day 1 demo: the double entry. (This one goes wrong on purpose.)

Run it from this day's folder:
    uv run demos/the_double_entry.py

The counting house keeps a ledger: a list of entries, with a reducer
that adds each node's new entries on the end. The auditor, a subgraph,
shares the ledger and adds an entry of its own. Watch what happens to the
entries that were there before the auditor ran. Then see the fix. The
numbered comments match the lesson.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class LedgerState(TypedDict):
    ledger: Annotated[list[str], operator.add]
    gold: int


class AuditInput(TypedDict):
    # 3. The fix: the auditor only takes in the gold. It doesn't need the
    #    ledger to start its work.
    gold: int


def check_books(state: LedgerState) -> dict:
    return {'ledger': [f'Audit: {state["gold"]} gold counted.']}


def build_auditor(fixed: bool) -> CompiledStateGraph:
    if fixed:
        builder = StateGraph(LedgerState, input_schema=AuditInput)
    else:
        builder = StateGraph(LedgerState)

    builder.add_node(check_books)
    builder.add_edge(START, 'check_books')
    builder.add_edge('check_books', END)
    return builder.compile()


def record_sale(state: LedgerState) -> dict:
    return {'ledger': ['Sold a cart of wool for 40 gold.'], 'gold': state['gold'] + 40}


def build_graph(fixed: bool) -> CompiledStateGraph:
    builder = StateGraph(LedgerState)
    builder.add_node(record_sale)
    builder.add_node('audit', build_auditor(fixed))
    builder.add_edge(START, 'record_sale')
    builder.add_edge('record_sale', 'audit')
    builder.add_edge('audit', END)
    return builder.compile()


def main() -> None:
    start = {'ledger': ['Opened the books.'], 'gold': 10}

    # 1. The auditor gets the whole ledger, adds its entry, and hands the
    #    whole ledger back. The reducer adds all of it on the end again.
    print('Without the fix:')
    for entry in build_graph(fixed=False).invoke(start)['ledger']:
        print(f'  {entry}')

    # 2. With an input schema, the auditor's ledger starts empty, so it
    #    hands back only its own entry.
    print('\nWith the fix:')
    for entry in build_graph(fixed=True).invoke(start)['ledger']:
        print(f'  {entry}')


if __name__ == '__main__':
    main()
