"""Tests for day 1's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langgraph.graph.state import CompiledStateGraph


# ---------- Exercise 1: welcome ----------


def test_ex1_node_returns_greeting(load):
    ex = load('ex1_welcome')
    assert ex.welcome({'name': 'Ada'}) == {'greeting': 'Welcome to Hollowmere, Ada!'}


def test_ex1_full_graph(load):
    ex = load('ex1_welcome')
    assert ex.build_graph().invoke({'name': 'Grace'}) == {
        'name': 'Grace',
        'greeting': 'Welcome to Hollowmere, Grace!',
    }


# ---------- Exercise 2: temperature ----------


@pytest.mark.parametrize(('celsius', 'fahrenheit'), [(0, 32), (100, 212), (-40, -40), (37, 98.6)])
def test_ex2_convert_node(load, celsius, fahrenheit):
    ex = load('ex2_temperature')
    assert ex.convert({'celsius': celsius}) == {'fahrenheit': pytest.approx(fahrenheit)}


def test_ex2_build_graph_returns_compiled_graph(load):
    ex = load('ex2_temperature')
    assert isinstance(ex.build_graph(), CompiledStateGraph), 'Did you forget to call .compile()?'


def test_ex2_graph_has_a_node_called_convert(load):
    ex = load('ex2_temperature')
    assert 'convert' in ex.build_graph().get_graph().nodes


def test_ex2_full_graph(load):
    ex = load('ex2_temperature')
    assert ex.build_graph().invoke({'celsius': 100}) == {'celsius': 100, 'fahrenheit': 212.0}
