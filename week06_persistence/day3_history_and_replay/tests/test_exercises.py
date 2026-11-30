"""Tests for day 3's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from types import SimpleNamespace

import pytest

# ---------- Exercise 1: the chronicle ----------


def march(exercise):
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'march'}}
    graph.invoke({'place': 'Lanternfell'}, config)
    return graph, config


def test_ex1_chronicle_is_oldest_first(load):
    exercise = load('ex1_the_chronicle')
    graph, config = march(exercise)
    assert exercise.chronicle(graph, config) == [
        'Lanternfell',
        'the Old Road',
        'the Stone Bridge',
        'the Watchtower',
    ]


def test_ex1_chronicle_of_a_new_thread_is_empty(load):
    exercise = load('ex1_the_chronicle')
    graph = exercise.build_graph()
    assert exercise.chronicle(graph, {'configurable': {'thread_id': 'nobody'}}) == []


@pytest.mark.parametrize(
    'step, place', [(0, 'Lanternfell'), (1, 'the Old Road'), (3, 'the Watchtower')]
)
def test_ex1_place_at_step(load, step, place):
    exercise = load('ex1_the_chronicle')
    graph, config = march(exercise)
    assert exercise.place_at_step(graph, config, step) == place


# ---------- Exercise 2: try the lock again ----------


@pytest.fixture
def vault(load, monkeypatch):
    """The vault, with a lock that fails, then opens."""
    exercise = load('ex2_try_again')
    rolls = iter([0.9, 0.1, 0.1])
    fake_random = SimpleNamespace(random=lambda: next(rolls))
    monkeypatch.setattr(exercise, 'random', fake_random)
    exercise.NODES_RUN.clear()
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'heist'}}
    graph.invoke({'inside': False, 'lock_open': False, 'loot': 0}, config)
    return exercise, graph, config


def test_ex2_finds_the_save_before_the_lock(vault):
    exercise, graph, config = vault
    found = exercise.save_before(graph, config, 'pick_lock')
    assert graph.get_state(found).next == ('pick_lock',)
    assert graph.get_state(found).values['inside'] is True


def test_ex2_try_again_opens_the_lock(vault):
    exercise, graph, config = vault
    result = exercise.try_again(graph, config, 'pick_lock')
    assert result['lock_open'] is True
    assert result['loot'] == 50


def test_ex2_try_again_does_not_sneak_in_again(vault):
    exercise, graph, config = vault
    exercise.try_again(graph, config, 'pick_lock')
    assert exercise.NODES_RUN == ['sneak_in', 'pick_lock', 'count_loot', 'pick_lock', 'count_loot']
    assert graph.get_state(config).values['loot'] == 50, 'the new run becomes the newest save'
