"""Tests for day 1's exercises.

These need no model and no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from typing import TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

FESTIVAL = {'lanterns': 0, 'fiddles_tuned': False, 'bonfire_lit': False}
HARVEST = {'sheaves': 0, 'grain': 0, 'flour': 0}


@pytest.fixture
def crier(load):
    exercise = load('ex1_the_town_crier')
    exercise.WORK_SECONDS = 0  # no waiting in the tests
    return exercise


def just_lanterns(exercise):
    """A graph with only the hang_lanterns node."""
    builder = StateGraph(exercise.Festival)
    builder.add_node(exercise.hang_lanterns)
    builder.add_edge(START, 'hang_lanterns')
    builder.add_edge('hang_lanterns', END)
    return builder.compile()


# ---------- Exercise 1: the town crier ----------


def test_ex1_hang_lanterns_calls_out_each_batch(crier):
    graph = just_lanterns(crier)
    called_out = list(graph.stream(FESTIVAL, stream_mode='custom'))
    assert called_out == [
        '10 of 40 lanterns hung.',
        '20 of 40 lanterns hung.',
        '30 of 40 lanterns hung.',
        '40 of 40 lanterns hung.',
    ]


def test_ex1_hang_lanterns_hangs_them_all(crier):
    assert just_lanterns(crier).invoke(FESTIVAL)['lanterns'] == 40


def test_ex1_cries_all_the_news_in_order(crier):
    news = list(crier.cry_news(crier.build_graph(), FESTIVAL))
    assert news == [
        '10 of 40 lanterns hung.',
        '20 of 40 lanterns hung.',
        '30 of 40 lanterns hung.',
        '40 of 40 lanterns hung.',
        'The fiddles are tuned.',
        'The bonfire is lit. Let the festival begin!',
    ]


class Jobs(TypedDict):
    done: bool


def test_ex1_news_comes_out_before_the_graph_finishes(crier):
    def first(state: Jobs, runtime: Runtime) -> dict:
        runtime.stream_writer('First job done.')
        return {'done': True}

    def second(state: Jobs) -> dict:
        raise RuntimeError('the second job has not been reached yet')

    builder = StateGraph(Jobs)
    builder.add_node(first)
    builder.add_node(second)
    builder.add_edge(START, 'first')
    builder.add_edge('first', 'second')
    builder.add_edge('second', END)
    news = crier.cry_news(builder.compile(), {'done': False})

    # Streaming hands over the first news while the second job is still to come.
    # Collecting everything first, or using invoke(), would hit the error here.
    assert next(news) == 'First job done.', 'yield each piece of news as it streams in'


# ---------- Exercise 2: the mill ledger ----------


def test_ex2_follow_keeps_everything_called_out(load):
    exercise = load('ex2_the_mill_ledger')
    called_out, final = exercise.follow(exercise.build_graph(), HARVEST)
    assert called_out == [
        'Reaping the north field.',
        'Threshing 30 sheaves.',
        'Milling 60 sacks of grain.',
    ]


def test_ex2_follow_gives_the_state_at_the_end(load):
    exercise = load('ex2_the_mill_ledger')
    called_out, final = exercise.follow(exercise.build_graph(), HARVEST)
    assert final == {'sheaves': 30, 'grain': 0, 'flour': 60}


def test_ex2_follow_runs_the_graph_only_once(load):
    exercise = load('ex2_the_mill_ledger')
    runs = []

    def count(state, runtime: Runtime) -> dict:
        runs.append(1)
        runtime.stream_writer('Counting.')
        return {'sheaves': 1}

    builder = StateGraph(exercise.Harvest)
    builder.add_node('count', count)
    builder.add_edge(START, 'count')
    builder.add_edge('count', END)
    called_out, final = exercise.follow(builder.compile(), HARVEST)
    assert len(runs) == 1, 'one stream, with both modes, gives both answers'
    assert called_out == ['Counting.']
    assert final['sheaves'] == 1
