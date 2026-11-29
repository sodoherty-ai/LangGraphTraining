"""Tests for day 2's exercises.

These tests save to files in a temporary folder that pytest makes for
each test (tmp_path), so they never touch your own saves.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import sqlite3

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

# ---------- Exercise 1: the moneylender's ledger ----------


def test_ex1_opens_a_sqlite_saver(load, tmp_path):
    exercise = load('ex1_the_ledger')
    path = tmp_path / 'ledger.sqlite'
    checkpointer = exercise.open_ledger(str(path))
    assert isinstance(checkpointer, SqliteSaver), 'return a SqliteSaver'
    exercise.lend(exercise.build_graph(checkpointer), 'tam', 5)
    assert path.exists(), 'save to the file at path'


def test_ex1_adds_up_the_loans(load, tmp_path):
    exercise = load('ex1_the_ledger')
    graph = exercise.build_graph(exercise.open_ledger(str(tmp_path / 'ledger.sqlite')))
    assert exercise.lend(graph, 'tam', 5) == 6
    assert exercise.lend(graph, 'tam', 10) == 17
    assert exercise.lend(graph, 'mara', 2) == 3, "use the borrower's name as the thread_id"


def test_ex1_the_debts_survive_a_restart(load, tmp_path):
    exercise = load('ex1_the_ledger')
    path = str(tmp_path / 'ledger.sqlite')
    exercise.lend(exercise.build_graph(exercise.open_ledger(path)), 'tam', 5)

    # A brand new saver on the same file, as if the program had restarted.
    graph = exercise.build_graph(exercise.open_ledger(path))
    assert exercise.lend(graph, 'tam', 1) == 8


# ---------- Exercise 2: the guest book ----------


def stay(exercise, checkpointer, guest, nights=1):
    graph = exercise.build_graph(checkpointer)
    graph.invoke({'nights': nights}, {'configurable': {'thread_id': guest}})


def test_ex2_lists_each_guest_once_sorted(load):
    exercise = load('ex2_the_guest_book')
    checkpointer = InMemorySaver()
    for guest in ['tam', 'mara', 'tam', 'bram']:
        stay(exercise, checkpointer, guest)

    assert exercise.guests(checkpointer) == ['bram', 'mara', 'tam']


def test_ex2_an_empty_book_has_no_guests(load):
    exercise = load('ex2_the_guest_book')
    assert exercise.guests(InMemorySaver()) == []


def test_ex2_forgets_one_guest(load, tmp_path):
    exercise = load('ex2_the_guest_book')
    connection = sqlite3.connect(tmp_path / 'inn.sqlite', check_same_thread=False)
    checkpointer = SqliteSaver(connection)
    for guest in ['tam', 'mara', 'tam']:
        stay(exercise, checkpointer, guest)

    exercise.forget(checkpointer, 'tam')
    assert exercise.guests(checkpointer) == ['mara']
    graph = exercise.build_graph(checkpointer)
    assert graph.get_state({'configurable': {'thread_id': 'tam'}}).values == {}
