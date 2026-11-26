"""Tests for day 2's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest


# ---------- Exercise 1: countdown ----------


@pytest.mark.parametrize('count, next_node', [(3, 'tick'), (1, 'tick'), (0, 'launch')])
def test_ex1_route_countdown(load, count, next_node):
    exercise = load('ex1_countdown')
    assert exercise.route_countdown({'count': count}) == next_node


def test_ex1_countdown_from_three(load):
    exercise = load('ex1_countdown')
    result = exercise.build_graph().invoke({'count': 3})
    assert result == {'count': 0, 'log': ['3...', '2...', '1...', 'Lift off!']}


def test_ex1_countdown_from_one(load):
    exercise = load('ex1_countdown')
    assert exercise.build_graph().invoke({'count': 1})['log'] == ['1...', 'Lift off!']


def test_ex1_the_graph_has_a_loop(load):
    exercise = load('ex1_countdown')
    edges = {(edge.source, edge.target) for edge in exercise.build_graph().get_graph().edges}
    assert ('tick', 'tick') in edges
    assert ('tick', 'launch') in edges


# ---------- Exercise 2: a bouncing ball ----------


def test_ex2_enough_steps(load):
    exercise = load('ex2_bouncing_ball')
    assert exercise.drop_ball(100, 30) == 14


def test_ex2_small_drop(load):
    exercise = load('ex2_bouncing_ball')
    assert exercise.drop_ball(1, 5) == 1


def test_ex2_too_many_bounces(load):
    exercise = load('ex2_bouncing_ball')
    assert exercise.drop_ball(100, 10) is None


def test_ex2_a_huge_drop_gives_up(load):
    exercise = load('ex2_bouncing_ball')
    assert exercise.drop_ball(1_000_000, 25) is None
