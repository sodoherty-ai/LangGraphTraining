"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import typing


# ---------- Exercise 1: the potion shop's public face ----------


def test_ex1_input_schema(load):
    exercise = load('ex1_potion_shop')
    assert typing.get_type_hints(exercise.PotionInput) == {'ingredients': list[str]}


def test_ex1_output_schema(load):
    exercise = load('ex1_potion_shop')
    assert typing.get_type_hints(exercise.PotionOutput) == {'potion': str, 'strength': int}


def test_ex1_graph_accepts_only_ingredients(load):
    exercise = load('ex1_potion_shop')
    schema = exercise.build_graph().get_input_jsonschema()
    assert list(schema['properties']) == ['ingredients']


def test_ex1_graph_returns_only_the_potion(load):
    exercise = load('ex1_potion_shop')
    result = exercise.build_graph().invoke({'ingredients': ['frog', 'moss']})
    assert result == {'potion': 'green potion', 'strength': 2}


def test_ex1_extra_input_is_ignored(load):
    exercise = load('ex1_potion_shop')
    result = exercise.build_graph().invoke({'ingredients': ['moss'], 'colour': 'gold'})
    assert result == {'potion': 'blue potion', 'strength': 1}


# ---------- Exercise 2: the secret recipe ----------


def test_ex2_recipe_note(load):
    exercise = load('ex2_secret_recipe')
    assert typing.get_type_hints(exercise.RecipeNote) == {'secret_ingredient': str}


def test_ex2_brew_reads_the_note(load):
    exercise = load('ex2_secret_recipe')
    hints = typing.get_type_hints(exercise.brew)
    assert hints['state'] is exercise.RecipeNote, "brew's state should be a RecipeNote"


def test_ex2_stew_uses_the_secret(load):
    exercise = load('ex2_secret_recipe')
    result = exercise.build_graph().invoke({'guest': 'Ada'})
    assert result['stew'] == 'a stew with a hint of moonberries'


def test_ex2_secret_stays_private(load):
    exercise = load('ex2_secret_recipe')
    result = exercise.build_graph().invoke({'guest': 'Ada'})
    assert result == {'guest': 'Ada', 'stew': 'a stew with a hint of moonberries'}


def test_ex2_caller_cannot_pass_the_secret(load):
    exercise = load('ex2_secret_recipe')
    result = exercise.build_graph().invoke({'guest': 'Bo', 'secret_ingredient': 'socks'})
    assert result['stew'] == 'a stew with a hint of moonberries'
