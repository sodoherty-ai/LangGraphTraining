"""Tests for day 4's exercises.

No model is needed. The tests make forging quicker, and break the
shovel on purpose, then check what happens when the hunt carries on.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import time

import pytest

# ---------- Exercise 1: the smithy ----------


@pytest.fixture
def smithy(load, monkeypatch):
    exercise = load('ex1_the_smithy')
    monkeypatch.setattr(exercise, 'FORGING_SECONDS', 0.3)
    return exercise


def test_ex1_the_delivery_note(smithy):
    note = smithy.smithy.invoke(['sword', 'axe head'], {'configurable': {'thread_id': '1'}})
    assert note == 'Delivered: a fine sword, a fine axe head.'


def test_ex1_forges_all_at_once(smithy):
    started = time.monotonic()
    note = smithy.smithy.invoke(
        ['sword', 'dagger', 'axe head'], {'configurable': {'thread_id': '1'}}
    )
    seconds = time.monotonic() - started
    assert note == 'Delivered: a fine sword, a fine dagger, a fine axe head.'
    assert seconds < 0.6, (
        f'three items took {seconds:.1f}s: start every forge() before calling .result() on any'
    )


def test_ex1_forge_is_a_task(smithy):
    with pytest.raises(RuntimeError):
        # A task can only run inside an entrypoint, so this should fail.
        smithy.forge('sword')


# ---------- Exercise 2: the treasure hunt ----------


def test_ex2_a_hunt(load):
    exercise = load('ex2_the_treasure_hunt')
    result = exercise.hunt.invoke(exercise.MAP, {'configurable': {'thread_id': 'wren'}})
    assert result == {'found': ['a silver ring', 'a golden goblet'], 'total': 2}
    assert exercise.vault.finds == ['a silver ring', 'a golden goblet']


def test_ex2_carries_on_after_the_shovel_breaks(load):
    exercise = load('ex2_the_treasure_hunt')
    config = {'configurable': {'thread_id': 'wren'}}
    exercise.shovel.breaks_at = 'crypt'
    with pytest.raises(exercise.ShovelBroke):
        exercise.hunt.invoke(exercise.MAP, config)

    result = exercise.hunt.invoke(None, config)
    assert result == {'found': ['a silver ring', 'a golden goblet'], 'total': 2}
    assert exercise.shovel.dug == ['old well', 'hedge maze', 'crypt', 'crypt'], (
        'the places dug before the shovel broke should not be dug again'
    )
    assert exercise.vault.finds == ['a silver ring', 'a golden goblet'], (
        'each find should go to the vault once: claim it with the claim() task'
    )


def test_ex2_keeps_a_running_total(load):
    exercise = load('ex2_the_treasure_hunt')
    config = {'configurable': {'thread_id': 'wren'}}
    exercise.hunt.invoke(exercise.MAP, config)
    result = exercise.hunt.invoke(['bridge'], config)
    assert result == {'found': ['a lost boot'], 'total': 3}, (
        "add today's finds to previous, and save the total with entrypoint.final()"
    )

    other = exercise.hunt.invoke(['bridge'], {'configurable': {'thread_id': 'brin'}})
    assert other == {'found': ['a lost boot'], 'total': 1}, 'a new thread starts from 0'
