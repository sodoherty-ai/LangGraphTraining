"""Tests for day 1's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest


def edges_of(graph) -> set[tuple[str, str, bool]]:
    """Every edge in a compiled graph, as (from, to, is_conditional)."""
    return {(edge.source, edge.target, edge.conditional) for edge in graph.get_graph().edges}


# ---------- Exercise 1: ticket triage ----------


@pytest.mark.parametrize(
    'ticket, team',
    [
        ('i want a refund', 'refunds'),
        ('refund please, the app crashed', 'refunds'),
        ('there is an error on the login page', 'engineering'),
        ('the game crashed', 'engineering'),
        ('love the game!', 'general'),
        ('', 'general'),
    ],
)
def test_ex1_route_ticket(load, ticket, team):
    exercise = load('ex1_ticket_triage')
    assert exercise.route_ticket({'ticket': ticket}) == team


def test_ex1_graph_branches_after_read_ticket(load):
    exercise = load('ex1_ticket_triage')
    edges = edges_of(exercise.build_graph())
    for team in ['refunds', 'engineering', 'general']:
        assert ('read_ticket', team, True) in edges


@pytest.mark.parametrize(
    'ticket, team',
    [('I want a REFUND', 'refunds'), ('Error 42', 'engineering'), ('Hello', 'general')],
)
def test_ex1_full_graph(load, ticket, team):
    exercise = load('ex1_ticket_triage')
    assert exercise.build_graph().invoke({'ticket': ticket})['team'] == team


# ---------- Exercise 2: quiz results ----------


@pytest.mark.parametrize(
    'score, label',
    [(10, 'distinction'), (9, 'distinction'), (8, 'pass'), (5, 'pass'), (4, 'fail'), (0, 'fail')],
)
def test_ex2_route_by_grade(load, score, label):
    exercise = load('ex2_quiz_results')
    assert exercise.route_by_grade({'score': score}) == label


def test_ex2_graph_branches_after_mark(load):
    exercise = load('ex2_quiz_results')
    edges = edges_of(exercise.build_graph())
    for node_name in ['award_medal', 'award_certificate', 'offer_retry']:
        assert ('mark', node_name, True) in edges


@pytest.mark.parametrize(
    'right_answers, reward',
    [(10, 'a gold medal'), (6, 'a certificate'), (2, 'another try')],
)
def test_ex2_full_graph(load, right_answers, reward):
    exercise = load('ex2_quiz_results')
    answers = [True] * right_answers + [False] * (10 - right_answers)
    assert exercise.build_graph().invoke({'answers': answers})['reward'] == reward
