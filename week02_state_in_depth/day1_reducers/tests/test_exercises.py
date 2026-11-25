"""Tests for day 1's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import operator
import typing


# ---------- Exercise 1: pack your bag, the reducer way ----------


def test_ex1_bag_has_a_reducer(load):
    exercise = load('ex1_pack_with_a_reducer')
    bag_type = typing.get_type_hints(exercise.BagState, include_extras=True)['bag']
    assert typing.get_origin(bag_type) is typing.Annotated, (
        'bag should be Annotated[list[str], operator.add]'
    )
    assert bag_type.__metadata__[0] is operator.add


def test_ex1_full_graph(load):
    exercise = load('ex1_pack_with_a_reducer')
    assert exercise.build_graph().invoke({'bag': ['map']}) == {
        'bag': ['map', 'bread', 'apple', 'rope', 'torch'],
        'item_count': 5,
    }


def test_ex1_empty_start(load):
    exercise = load('ex1_pack_with_a_reducer')
    assert exercise.build_graph().invoke({})['item_count'] == 4


# ---------- Exercise 2: double trouble ----------


def test_ex2_enter_cave_returns_only_the_change(load):
    exercise = load('ex2_double_trouble')
    update = exercise.enter_cave({'journal': ['You wake up.'], 'xp': 100})
    assert update == {'journal': ['You enter the cave.'], 'xp': 10}


def test_ex2_leave_cave_returns_only_the_change(load):
    exercise = load('ex2_double_trouble')
    update = exercise.leave_cave({'journal': ['You wake up.'], 'xp': 100})
    assert update == {'journal': ['You leave the cave.'], 'xp': 5}


def test_ex2_full_trip(load):
    exercise = load('ex2_double_trouble')
    result = exercise.build_graph().invoke({'journal': ['You wake up.'], 'xp': 100})
    assert result == {
        'journal': [
            'You wake up.',
            'You enter the cave.',
            'You fight a bat and win.',
            'You leave the cave.',
        ],
        'xp': 135,
    }
