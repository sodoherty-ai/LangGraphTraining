"""Tests for day 1's exercises.

fake_model() gives replies chosen in advance, and tool_call() makes a
reply that asks for a tool. So these tests never call a real model.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool

# ---------- Exercise 1: shop tools ----------


@pytest.mark.parametrize('name', ['price_of', 'total_cost'])
def test_ex1_is_a_tool(load, name):
    exercise = load('ex1_shop_tools')
    assert isinstance(getattr(exercise, name), BaseTool), f'put @tool above {name}()'


@pytest.mark.parametrize('name', ['price_of', 'total_cost'])
def test_ex1_docstring_is_written_for_the_model(load, name):
    exercise = load('ex1_shop_tools')
    shop_tool = getattr(exercise, name)
    assert isinstance(shop_tool, BaseTool), f'put @tool above {name}()'
    assert len(shop_tool.description) > 20, f'give {name} a docstring that says what it does'


def test_ex1_arguments(load):
    exercise = load('ex1_shop_tools')
    assert list(exercise.price_of.args) == ['item']
    assert list(exercise.total_cost.args) == ['item', 'quantity']
    assert exercise.total_cost.args['quantity']['type'] == 'integer', 'keep the int type hint'


@pytest.mark.parametrize(
    'item, expected',
    [('rope', 'A rope costs 8 gold.'), ('dragon', "The shop doesn't sell dragon.")],
)
def test_ex1_price_of(load, item, expected):
    exercise = load('ex1_shop_tools')
    assert exercise.price_of.invoke({'item': item}) == expected


@pytest.mark.parametrize(
    'item, quantity, expected',
    [
        ('potion', 3, '3 x potion costs 36 gold.'),
        ('dragon', 2, "The shop doesn't sell dragon."),
    ],
)
def test_ex1_total_cost(load, item, quantity, expected):
    exercise = load('ex1_shop_tools')
    assert exercise.total_cost.invoke({'item': item, 'quantity': quantity}) == expected


# ---------- Exercise 2: ask the shopkeeper ----------


def test_ex2_run_tool_calls(load):
    exercise = load('ex2_ask_the_shopkeeper')
    reply = AIMessage(
        content='',
        tool_calls=[
            {'name': 'price_of', 'args': {'item': 'rope'}, 'id': 'call_a'},
            {'name': 'total_cost', 'args': {'item': 'torch', 'quantity': 2}, 'id': 'call_b'},
        ],
    )
    results = exercise.run_tool_calls(reply)
    assert [type(result) for result in results] == [ToolMessage, ToolMessage], (
        'invoke each tool with the whole call, which gives back a ToolMessage'
    )
    assert [result.text for result in results] == [
        'A rope costs 8 gold.',
        '2 x torch costs 10 gold.',
    ]
    assert [result.tool_call_id for result in results] == ['call_a', 'call_b']


def test_ex2_ask_uses_a_tool(load, fake_model, tool_call):
    exercise = load('ex2_ask_the_shopkeeper')
    model = fake_model(tool_call('price_of', item='rope'), 'A rope is 8 gold, friend.')
    assert exercise.ask(model, 'How much is a rope?') == 'A rope is 8 gold, friend.'
    assert model.tool_names == ['price_of', 'total_cost'], 'bind TOOLS to the model'
    assert len(model.prompts) == 2, 'call the model again after running the tools'
    first, second = model.prompts
    assert isinstance(first[0], SystemMessage) and first[0].text == exercise.SHOP_PROMPT
    assert first[1].text == 'How much is a rope?'
    assert second[-2].tool_calls, "send the model's reply back, before the tool results"
    assert isinstance(second[-1], ToolMessage), 'send the tool results back to the model'
    assert second[-1].text == 'A rope costs 8 gold.'


def test_ex2_ask_without_a_tool(load, fake_model):
    exercise = load('ex2_ask_the_shopkeeper')
    model = fake_model('Good morning!')
    assert exercise.ask(model, 'Hello') == 'Good morning!'
    assert len(model.prompts) == 1, 'with no tool calls, return the first reply'
