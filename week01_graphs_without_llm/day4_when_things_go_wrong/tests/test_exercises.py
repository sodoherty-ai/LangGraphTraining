"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k fix_the_graph   # just exercise 1
"""

import pytest


# ---------- Exercise 1: fix the graph ----------


@pytest.fixture
def fix_the_graph(load):
    return load('ex1_fix_the_graph')


def test_ex1_graph_compiles(fix_the_graph):
    fix_the_graph.build_graph()


def test_ex1_shout_returns_a_dict(fix_the_graph):
    assert fix_the_graph.shout({'message': 'hi'}) == {'message': 'HI'}


def test_ex1_exclaim_writes_the_right_key(fix_the_graph):
    assert fix_the_graph.exclaim({'message': 'HI'}) == {'message': 'HI!!!'}


def test_ex1_full_run(fix_the_graph):
    assert fix_the_graph.build_graph().invoke({'message': 'hello'}) == {'message': 'HELLO!!!'}


# ---------- Exercise 2 (challenge): build from a list ----------


@pytest.fixture
def build_from_list(load):
    return load('ex2_build_from_list')


def add(amount):
    """Make a node that adds `amount` to the value."""
    def node(state):
        return {'value': state['value'] + amount}

    return node


def times(factor):
    """Make a node that multiplies the value by `factor`."""
    def node(state):
        return {'value': state['value'] * factor}

    return node


def test_ex2_single_step(build_from_list):
    graph = build_from_list.build_pipeline([('plus_one', add(1))])
    assert graph.invoke({'value': 1}) == {'value': 2}


def test_ex2_order_matters(build_from_list):
    add_then_double = build_from_list.build_pipeline([('plus_one', add(1)), ('double', times(2))])
    double_then_add = build_from_list.build_pipeline([('double', times(2)), ('plus_one', add(1))])
    assert add_then_double.invoke({'value': 5}) == {'value': 12}
    assert double_then_add.invoke({'value': 5}) == {'value': 11}


def test_ex2_long_pipeline(build_from_list):
    steps = [(f'step_{number}', add(1)) for number in range(20)]
    assert build_from_list.build_pipeline(steps).invoke({'value': 0}) == {'value': 20}


def test_ex2_edges_form_a_chain(build_from_list):
    steps = [('first', add(1)), ('second', add(1)), ('third', add(1))]
    graph = build_from_list.build_pipeline(steps)
    edges = {(edge.source, edge.target) for edge in graph.get_graph().edges}
    assert edges == {
        ('__start__', 'first'),
        ('first', 'second'),
        ('second', 'third'),
        ('third', '__end__'),
    }


def test_ex2_empty_steps_raises(build_from_list):
    with pytest.raises(ValueError):
        build_from_list.build_pipeline([])
