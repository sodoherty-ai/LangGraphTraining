"""Tests for day 3's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langgraph.graph import END
from langgraph.types import Command


# ---------- Exercise 1: the castle gate ----------


@pytest.mark.parametrize('password', ['swordfish', ' Swordfish ', 'SWORDFISH'])
def test_ex1_right_password(load, password):
    exercise = load('ex1_castle_gate')
    command = exercise.guard({'password': password})
    assert isinstance(command, Command), 'guard should return a Command'
    assert command.goto == 'courtyard'
    assert command.update == {'message': 'The gate opens.'}


def test_ex1_wrong_password(load):
    exercise = load('ex1_castle_gate')
    command = exercise.guard({'password': 'open sesame'})
    assert isinstance(command, Command), 'guard should return a Command'
    assert command.goto == 'moat'
    assert command.update == {'message': 'Wrong!'}


def test_ex1_full_graph(load):
    exercise = load('ex1_castle_gate')
    graph = exercise.build_graph()
    assert graph.invoke({'password': 'swordfish'})['where'] == 'in the courtyard'
    assert graph.invoke({'password': 'fish'}) == {
        'password': 'fish',
        'message': 'Wrong!',
        'where': 'in the moat',
    }


# ---------- Exercise 2: a traffic light ----------


def test_ex2_one_change_then_stop(load):
    exercise = load('ex2_traffic_light')
    command = exercise.change_light({'light': 'red', 'changes': 0, 'max_changes': 1})
    assert isinstance(command, Command), 'change_light should return a Command'
    assert command.goto == END
    assert command.update == {'light': 'green', 'changes': 1, 'history': ['green']}


def test_ex2_goes_round_again(load):
    exercise = load('ex2_traffic_light')
    command = exercise.change_light({'light': 'green', 'changes': 1, 'max_changes': 3})
    assert command.goto == 'change_light'
    assert command.update == {'light': 'amber', 'changes': 2, 'history': ['amber']}


def test_ex2_full_graph(load):
    exercise = load('ex2_traffic_light')
    result = exercise.build_graph().invoke({'light': 'green', 'changes': 0, 'max_changes': 4})
    assert result == {
        'light': 'amber',
        'changes': 4,
        'max_changes': 4,
        'history': ['amber', 'red', 'green', 'amber'],
    }
