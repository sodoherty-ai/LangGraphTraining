"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest


# ---------- Exercise 1: fix the graph ----------


@pytest.fixture
def ex1(load):
    return load('ex1_fix_the_graph')


def test_ex1_graph_compiles(ex1):
    ex1.build_graph()


def test_ex1_shout_returns_a_dict(ex1):
    assert ex1.shout({'message': 'hi'}) == {'message': 'HI'}


def test_ex1_exclaim_writes_the_right_key(ex1):
    assert ex1.exclaim({'message': 'HI'}) == {'message': 'HI!!!'}


def test_ex1_full_run(ex1):
    assert ex1.build_graph().invoke({'message': 'hello'}) == {'message': 'HELLO!!!'}


# ---------- Exercise 2 (challenge): build from a list ----------


@pytest.fixture
def ex2(load):
    return load('ex2_build_from_list')


def add(n):
    return lambda state: {'value': state['value'] + n}


def times(n):
    return lambda state: {'value': state['value'] * n}


def test_ex2_single_step(ex2):
    assert ex2.build_pipeline([('plus_one', add(1))]).invoke({'value': 1}) == {'value': 2}


def test_ex2_order_matters(ex2):
    a = ex2.build_pipeline([('plus_one', add(1)), ('double', times(2))])
    b = ex2.build_pipeline([('double', times(2)), ('plus_one', add(1))])
    assert a.invoke({'value': 5}) == {'value': 12}
    assert b.invoke({'value': 5}) == {'value': 11}


def test_ex2_long_pipeline(ex2):
    steps = [(f'step_{i}', add(1)) for i in range(20)]
    assert ex2.build_pipeline(steps).invoke({'value': 0}) == {'value': 20}


def test_ex2_edges_form_a_chain(ex2):
    graph = ex2.build_pipeline([('a', add(1)), ('b', add(1)), ('c', add(1))])
    edges = {(e.source, e.target) for e in graph.get_graph().edges}
    assert edges == {('__start__', 'a'), ('a', 'b'), ('b', 'c'), ('c', '__end__')}


def test_ex2_empty_steps_raises(ex2):
    with pytest.raises(ValueError):
        ex2.build_pipeline([])
