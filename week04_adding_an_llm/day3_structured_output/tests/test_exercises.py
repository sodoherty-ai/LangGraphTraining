"""Tests for day 3's exercises.

fake_model() can also stand in for structured output: give it a Pydantic
object, and with_structured_output() returns that object.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from pydantic import ValidationError

# ---------- Exercise 1: a potion order ----------


def test_ex1_order_has_the_three_fields(load):
    exercise = load('ex1_potion_order')
    fields = exercise.PotionOrder.model_fields
    assert set(fields) == {'potion', 'quantity', 'gift_wrap'}
    for name, field in fields.items():
        assert field.description, f'give {name} a Field(description=...) for the model'


def test_ex1_order_accepts_a_good_order(load):
    exercise = load('ex1_potion_order')
    order = exercise.PotionOrder(potion='strength', quantity=2, gift_wrap=False)
    assert (order.potion, order.quantity, order.gift_wrap) == ('strength', 2, False)


@pytest.mark.parametrize(
    'potion, quantity',
    [('beer', 1), ('healing', 0), ('healing', -3)],
)
def test_ex1_order_rejects_a_bad_order(load, potion, quantity):
    exercise = load('ex1_potion_order')
    with pytest.raises(ValidationError):
        exercise.PotionOrder(potion=potion, quantity=quantity, gift_wrap=False)


def test_ex1_graph_reads_the_order(load, fake_model):
    exercise = load('ex1_potion_order')
    order = exercise.PotionOrder(potion='healing', quantity=3, gift_wrap=True)
    model = fake_model(order)
    result = exercise.build_graph().invoke(
        {'message': 'Three healing, wrapped'}, context=exercise.Context(model=model)
    )
    assert result['order'] == order
    assert result['total'] == 38
    system, human = model.prompts[0]
    assert system.type == 'system', 'send ORDER_PROMPT first, as a SystemMessage'
    assert system.text == exercise.ORDER_PROMPT
    assert human.text == 'Three healing, wrapped', 'send the message to the model'


# ---------- Exercise 2: the gate guard ----------


@pytest.mark.parametrize(
    'intent, next_node',
    [('friendly', 'welcome'), ('trader', 'send_to_market'), ('hostile', 'raise_alarm')],
)
def test_ex2_route_by_intent(load, intent, next_node):
    exercise = load('ex2_the_gate_guard')
    judgement = exercise.Judgement(intent=intent, reason='Because.')
    assert exercise.route_by_intent({'judgement': judgement}) == next_node


@pytest.mark.parametrize(
    'intent, response',
    [
        ('friendly', 'Welcome to Lanternfell, traveller.'),
        ('trader', 'The market is down the hill. Mind the tolls.'),
        ('hostile', 'Guards! To the gate!'),
    ],
)
def test_ex2_graph_acts_on_the_judgement(load, fake_model, intent, response):
    exercise = load('ex2_the_gate_guard')
    judgement = exercise.Judgement(intent=intent, reason='Because.')
    model = fake_model(judgement)
    result = exercise.build_graph().invoke(
        {'words': 'Hello there'}, context=exercise.Context(model=model)
    )
    assert result['judgement'] == judgement
    assert result['response'] == response
    system, human = model.prompts[0]
    assert system.type == 'system', 'send GUARD_PROMPT first, as a SystemMessage'
    assert system.text == exercise.GUARD_PROMPT
    assert human.text == 'Hello there', "send the traveller's words to the model"
