"""Tests for day 3's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from pydantic import ValidationError


# ---------- Exercise 1: a dataclass hero ----------


def test_ex1_defaults(load):
    exercise = load('ex1_dataclass_hero')
    hero = exercise.HeroState(name='Ada')
    assert (hero.level, hero.hp, hero.items) == (1, 10, [])


def test_ex1_each_hero_gets_its_own_list(load):
    exercise = load('ex1_dataclass_hero')
    first = exercise.HeroState(name='Ada')
    second = exercise.HeroState(name='Bo')
    assert first.items is not second.items


def test_ex1_name_is_required(load):
    exercise = load('ex1_dataclass_hero')
    with pytest.raises(TypeError):
        exercise.HeroState()


def test_ex1_train(load):
    exercise = load('ex1_dataclass_hero')
    update = exercise.train(exercise.HeroState(name='Ada', level=4, hp=30, items=['map']))
    assert update == {'level': 5, 'hp': 35, 'items': ['map', 'training sword']}


def test_ex1_full_graph(load):
    exercise = load('ex1_dataclass_hero')
    assert exercise.build_graph().invoke({'name': 'Ada'}) == {
        'name': 'Ada',
        'level': 2,
        'hp': 15,
        'items': ['training sword'],
    }


# ---------- Exercise 2: a shop order that checks itself ----------


def test_ex2_good_order(load):
    exercise = load('ex2_shop_order')
    result = exercise.build_graph().invoke({'item': 'rope', 'quantity': 3})
    assert result == {'item': 'rope', 'quantity': 3, 'total': 24}


def test_ex2_unknown_item_is_refused(load):
    exercise = load('ex2_shop_order')
    with pytest.raises(ValidationError, match='we do not sell dragon'):
        exercise.build_graph().invoke({'item': 'dragon'})


@pytest.mark.parametrize('quantity', [0, -1, 11])
def test_ex2_quantity_out_of_range_is_refused(load, quantity):
    exercise = load('ex2_shop_order')
    with pytest.raises(ValidationError, match='quantity must be from 1 to 10'):
        exercise.build_graph().invoke({'item': 'torch', 'quantity': quantity})


@pytest.mark.parametrize('quantity', [1, 10])
def test_ex2_quantity_edges_are_allowed(load, quantity):
    exercise = load('ex2_shop_order')
    result = exercise.build_graph().invoke({'item': 'torch', 'quantity': quantity})
    assert result['total'] == 5 * quantity


def test_ex2_text_quantity_is_converted(load):
    exercise = load('ex2_shop_order')
    result = exercise.build_graph().invoke({'item': 'potion', 'quantity': '2'})
    assert result['total'] == 24
