"""Tests for day 2's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""


# ---------- Exercise 1: predict the output ----------


def test_ex1_you_made_a_prediction(load):
    exercise = load('ex1_predict_the_output')
    assert exercise.PREDICTION is not None, 'Fill in PREDICTION before running the tests.'


def test_ex1_prediction_matches(load):
    exercise = load('ex1_predict_the_output')
    actual = exercise.build_graph().invoke(exercise.START_STATE)
    assert exercise.PREDICTION == actual


# ---------- Exercise 2: pack your bag ----------


def test_ex2_pack_food_adds(load):
    exercise = load('ex2_pack_your_bag')
    assert exercise.pack_food({'bag': ['map']}) == {'bag': ['map', 'bread', 'apple']}


def test_ex2_pack_tools_adds(load):
    exercise = load('ex2_pack_your_bag')
    assert exercise.pack_tools({'bag': ['map']}) == {'bag': ['map', 'rope', 'torch']}


def test_ex2_full_graph(load):
    exercise = load('ex2_pack_your_bag')
    assert exercise.build_graph().invoke({'bag': ['map']}) == {
        'bag': ['map', 'bread', 'apple', 'rope', 'torch'],
        'item_count': 5,
    }


def test_ex2_empty_bag(load):
    exercise = load('ex2_pack_your_bag')
    assert exercise.build_graph().invoke({'bag': []})['item_count'] == 4


def test_ex2_input_list_is_not_changed(load):
    """state['bag'] + [...] makes a new list. .append() would change the caller's list."""
    exercise = load('ex2_pack_your_bag')
    original = ['map']
    result = exercise.build_graph().invoke({'bag': original})
    assert result['bag'] == ['map', 'bread', 'apple', 'rope', 'torch']
    assert original == ['map']
