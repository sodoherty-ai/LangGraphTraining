"""Tests for day 3's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k text_pipeline   # just exercise 1
"""

from typing import TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


# ---------- Exercise 1: text pipeline ----------


@pytest.fixture
def text_pipeline(load):
    return load('ex1_text_pipeline')


def test_ex1_build_graph_returns_compiled_graph(text_pipeline):
    assert isinstance(text_pipeline.build_graph(), CompiledStateGraph)


def test_ex1_graph_has_the_three_nodes_in_order(text_pipeline):
    edges = {(edge.source, edge.target) for edge in text_pipeline.build_graph().get_graph().edges}
    assert edges == {
        ('__start__', 'clean'),
        ('clean', 'count'),
        ('count', 'summarise'),
        ('summarise', '__end__'),
    }


@pytest.mark.parametrize(
    ('raw', 'clean'),
    [
        ('Hello', 'hello'),
        ('  The   quick brown\nFox  ', 'the quick brown fox'),
        ('\tTabs\tand\n\nnewlines ', 'tabs and newlines'),
        ('   ', ''),
    ],
)
def test_ex1_clean_node(text_pipeline, raw, clean):
    assert text_pipeline.clean({'raw': raw}) == {'clean': clean}


def test_ex1_count_node(text_pipeline):
    assert text_pipeline.count({'clean': 'the quick brown fox'}) == {
        'word_count': 4,
        'char_count': 19,
        'longest_word': 'quick',
    }


def test_ex1_count_node_tie_goes_to_first_word(text_pipeline):
    assert text_pipeline.count({'clean': 'abc xyz'})['longest_word'] == 'abc'


def test_ex1_count_node_empty_text(text_pipeline):
    expected = {'word_count': 0, 'char_count': 0, 'longest_word': ''}
    assert text_pipeline.count({'clean': ''}) == expected


def test_ex1_full_run(text_pipeline):
    result = text_pipeline.build_graph().invoke({'raw': '  The   quick brown\nFox  '})
    assert result['summary'] == '4 words, 19 characters, longest word: quick'
    assert result['raw'] == '  The   quick brown\nFox  '


def test_ex1_full_run_empty_input(text_pipeline):
    result = text_pipeline.build_graph().invoke({'raw': '  '})
    assert result['summary'] == '0 words, 0 characters, longest word: -'


def test_ex1_nodes_return_only_what_they_change(text_pipeline):
    assert set(text_pipeline.clean({'raw': 'x'})) == {'clean'}
    assert 'raw' not in text_pipeline.count({'raw': 'x', 'clean': 'x'})


# ---------- Exercise 2: watch it run ----------


class Counter(TypedDict):
    count: int


@pytest.fixture
def counter_graph():
    def one(state):
        return {'count': state['count'] + 1}

    def two(state):
        return {'count': state['count'] * 2}

    def three(state):
        return {'count': state['count'] - 3}

    builder = StateGraph(Counter)
    builder.add_sequence([('one', one), ('two', two), ('three', three)])
    builder.add_edge(START, 'one')
    builder.add_edge('three', END)
    return builder.compile()


def test_ex2_nodes_in_order(load, counter_graph):
    exercise = load('ex2_watch_it_run')
    assert exercise.nodes_in_order(counter_graph, {'count': 0}) == ['one', 'two', 'three']


def test_ex2_changes_made_by(load, counter_graph):
    exercise = load('ex2_watch_it_run')
    assert exercise.changes_made_by(counter_graph, {'count': 5}, 'one') == {'count': 6}
    assert exercise.changes_made_by(counter_graph, {'count': 5}, 'two') == {'count': 12}
    assert exercise.changes_made_by(counter_graph, {'count': 5}, 'three') == {'count': 9}


def test_ex2_changes_made_by_unknown_node(load, counter_graph):
    exercise = load('ex2_watch_it_run')
    assert exercise.changes_made_by(counter_graph, {'count': 5}, 'four') is None
