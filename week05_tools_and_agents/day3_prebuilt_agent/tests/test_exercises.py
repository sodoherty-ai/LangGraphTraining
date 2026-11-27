"""Tests for day 3's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import BaseTool

# ---------- Exercise 1: the librarian ----------


def test_ex1_agent_answers_with_a_tool(load, fake_model, tool_call):
    exercise = load('ex1_the_librarian')
    model = fake_model(tool_call('find_books', topic='herbs'), 'Try The Green Shelf.')
    agent = exercise.build_agent(model)
    assert agent is not None, 'return the agent from build_agent()'
    result = agent.invoke({'messages': [HumanMessage('Anything on herbs?')]})
    assert result['messages'][-1].text == 'Try The Green Shelf.'
    assert model.tool_names == ['find_books'], 'give the agent the find_books tool'
    assert 'The Green Shelf' in model.prompts[1][-1].text, 'the tool result goes back'


def test_ex1_agent_uses_the_system_prompt(load, fake_model):
    exercise = load('ex1_the_librarian')
    model = fake_model('Hello.')
    agent = exercise.build_agent(model)
    assert agent is not None, 'return the agent from build_agent()'
    agent.invoke({'messages': [HumanMessage('Hi')]})
    first = model.prompts[0][0]
    assert isinstance(first, SystemMessage) and first.text == exercise.LIBRARIAN_PROMPT, (
        'pass system_prompt=LIBRARIAN_PROMPT'
    )


# ---------- Exercise 2: the bank ----------


def visit(exercise, model, player):
    agent = exercise.build_agent(model)
    assert agent is not None, 'return the agent from build_agent()'
    return agent.invoke(
        {'messages': [HumanMessage('Hello')]}, context=exercise.Context(player=player)
    )


@pytest.mark.parametrize('name', ['check_balance', 'withdraw'])
def test_ex2_tools_hide_the_runtime(load, name):
    exercise = load('ex2_the_bank')
    bank_tool = getattr(exercise, name)
    assert isinstance(bank_tool, BaseTool), f'put @tool above {name}()'
    assert 'runtime' not in bank_tool.args, 'the model never sees the runtime'


@pytest.mark.parametrize(
    'player, expected', [('mara', 'mara has 40 gold.'), ('tam', 'tam has 12 gold.')]
)
def test_ex2_balance_is_for_the_player_in_the_context(
    load, fake_model, tool_call, player, expected
):
    exercise = load('ex2_the_bank')
    model = fake_model(tool_call('check_balance'), 'Done.')
    visit(exercise, model, player)
    assert model.prompts[1][-1].text == expected


def test_ex2_withdraw(load, fake_model, tool_call):
    exercise = load('ex2_the_bank')
    model = fake_model(tool_call('withdraw', amount=30), 'Done.')
    visit(exercise, model, 'mara')
    assert model.prompts[1][-1].text == 'Withdrew 30 gold. mara has 10 gold left.'
    assert exercise.BALANCES == {'mara': 10, 'tam': 12}


def test_ex2_withdraw_too_much(load, fake_model, tool_call):
    exercise = load('ex2_the_bank')
    model = fake_model(tool_call('withdraw', amount=30), 'Sorry.')
    visit(exercise, model, 'tam')
    assert model.prompts[1][-1].text == 'Not enough gold. tam has 12 gold.'
    assert exercise.BALANCES == {'mara': 40, 'tam': 12}, 'change nothing'


def test_ex2_agent_setup(load, fake_model):
    exercise = load('ex2_the_bank')
    model = fake_model('Welcome.')
    agent = exercise.build_agent(model)
    assert agent is not None, 'return the agent from build_agent()'
    assert agent.builder.context_schema is exercise.Context, 'pass context_schema=Context'
    visit(exercise, model, 'tam')
    assert model.tool_names == ['check_balance', 'withdraw']
    assert model.prompts[0][0].text == exercise.CLERK_PROMPT
