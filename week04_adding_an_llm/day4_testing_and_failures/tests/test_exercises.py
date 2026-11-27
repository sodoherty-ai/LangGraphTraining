"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

# ---------- Exercise 1: test the fortune teller ----------
#
# Your checks run on the real fortune teller, and on broken copies of it.
# A good check passes on the real one, and fails on the broken one it's
# meant to catch.


def ignores_the_reply(state, runtime):
    runtime.context.model.invoke('Anything')
    return {'fortune': 'A dark stranger approaches.'}


def forgets_to_trim(state, runtime):
    reply = runtime.context.model.invoke('Anything')
    return {'fortune': reply.text}


def builder_for(exercise, tell_fortune, sign):
    """A build_graph() for a copy of the fortune teller, with these nodes."""

    def build_graph():
        builder = StateGraph(exercise.FortuneState, context_schema=exercise.Context)
        builder.add_node('tell_fortune', tell_fortune)
        builder.add_node('sign', sign)
        builder.add_edge(START, 'tell_fortune')
        builder.add_edge('tell_fortune', 'sign')
        builder.add_edge('sign', END)
        return builder.compile()

    return build_graph


@pytest.mark.parametrize(
    'check', ['check_fortune_is_the_reply', 'check_fortune_is_trimmed', 'check_fortune_is_signed']
)
def test_ex1_check_passes_on_the_real_fortune_teller(load, check):
    exercise = load('ex1_test_the_fortune_teller')
    getattr(exercise, check)(exercise.build_graph)


def test_ex1_check_catches_a_fortune_that_ignores_the_reply(load):
    exercise = load('ex1_test_the_fortune_teller')
    broken = builder_for(exercise, ignores_the_reply, exercise.sign)
    with pytest.raises(AssertionError):
        exercise.check_fortune_is_the_reply(broken)


def test_ex1_check_catches_a_fortune_that_is_not_trimmed(load):
    exercise = load('ex1_test_the_fortune_teller')
    broken = builder_for(exercise, forgets_to_trim, exercise.sign)
    with pytest.raises(AssertionError):
        exercise.check_fortune_is_trimmed(broken)


@pytest.mark.parametrize(
    'bad_signed',
    [
        lambda fortune: fortune,
        lambda fortune: f'{fortune}(Madame Zora)',
        lambda fortune: f'(Madame Zora) {fortune}',
    ],
    ids=['no signature', 'no space', 'signature first'],
)
def test_ex1_check_catches_a_bad_signature(load, bad_signed):
    exercise = load('ex1_test_the_fortune_teller')

    def bad_sign(state):
        return {'signed': bad_signed(state['fortune'])}

    broken = builder_for(exercise, exercise.tell_fortune, bad_sign)
    with pytest.raises(AssertionError):
        exercise.check_fortune_is_signed(broken)


# ---------- Exercise 2: cast a spell ----------


def cast(exercise, model, words='Burn the goblin'):
    graph = exercise.build_graph()
    return graph.invoke({'words': words}, context=exercise.Context(model=model))


def test_ex2_a_good_spell(load, fake_model):
    exercise = load('ex2_cast_a_spell')
    spell = exercise.Spell(name='fireball', target='the goblin')
    model = fake_model(spell)
    result = cast(exercise, model)
    assert result['spell'] == spell
    assert result['result'] == 'You cast fireball at the goblin!'
    system, human = model.prompts[0]
    assert system.type == 'system', 'send SPELL_PROMPT first, as a SystemMessage'
    assert system.text == exercise.SPELL_PROMPT
    assert human.text == 'Burn the goblin', 'send the words to the model'


def test_ex2_text_instead_of_a_spell_fizzles(load, fake_model):
    exercise = load('ex2_cast_a_spell')
    result = cast(exercise, fake_model(AIMessage('I am not sure what you mean.')))
    assert result['spell'] is None
    assert result['result'] == exercise.FIZZLE


def test_ex2_an_unknown_spell_fizzles(load, fake_model):
    exercise = load('ex2_cast_a_spell')
    soup = AIMessage(
        '', tool_calls=[{'name': 'Spell', 'args': {'name': 'soup', 'target': 'sky'}, 'id': '1'}]
    )
    result = cast(exercise, fake_model(soup), 'Make it rain soup')
    assert result['spell'] is None, 'a reply that fails the Spell checks should fizzle too'
    assert result['result'] == exercise.FIZZLE


def test_ex2_retries_a_failed_call(load, fake_model):
    exercise = load('ex2_cast_a_spell')
    spell = exercise.Spell(name='heal', target='my horse')
    model = fake_model(ConnectionError('busy'), ConnectionError('busy'), spell)
    result = cast(exercise, model, 'Fix up my poor horse')
    assert result['result'] == 'You cast heal at my horse!', 'add retry_policy to understand'


def test_ex2_gives_up_after_three_attempts(load, fake_model):
    exercise = load('ex2_cast_a_spell')
    spell = exercise.Spell(name='heal', target='my horse')
    model = fake_model(ConnectionError('1'), ConnectionError('2'), ConnectionError('3'), spell)
    with pytest.raises(ConnectionError):
        cast(exercise, model)
