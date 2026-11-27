"""Tests for day 1's exercises.

These tests never call a real model. fake_model() makes a stand-in that
gives the replies you list, so the tests are free and always give the
same result. Day 4 shows how it works.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

# ---------- Exercise 1: ask the innkeeper ----------


def test_ex1_build_messages(load):
    exercise = load('ex1_ask_the_innkeeper')
    messages = exercise.build_messages('Brom', 'Any rooms?')
    assert len(messages) == 2, 'build_messages() should return two messages'
    system, human = messages
    assert isinstance(system, SystemMessage), 'the first message should be a SystemMessage'
    assert system.content == (
        'You are Brom, the innkeeper of the Sleeping Fox. Answer in one short sentence.'
    )
    assert isinstance(human, HumanMessage), 'the second message should be a HumanMessage'
    assert human.content == 'Any rooms?'


def test_ex1_build_messages_uses_the_name(load):
    exercise = load('ex1_ask_the_innkeeper')
    system = exercise.build_messages('Mara', 'Hello')[0]
    assert system.content.startswith('You are Mara,')


def test_ex1_ask_returns_the_reply_text(load, fake_model):
    exercise = load('ex1_ask_the_innkeeper')
    model = fake_model('The stew, of course.')
    assert exercise.ask(model, 'Brom', 'What should I eat?') == 'The stew, of course.'


def test_ex1_ask_sends_the_messages(load, fake_model):
    exercise = load('ex1_ask_the_innkeeper')
    model = fake_model('The stew, of course.')
    exercise.ask(model, 'Brom', 'What should I eat?')
    assert len(model.prompts) == 1, 'ask() should call the model once'
    assert model.prompts[0] == exercise.build_messages('Brom', 'What should I eat?')


# ---------- Exercise 2: keep talking ----------


def test_ex2_start_chat(load):
    exercise = load('ex2_keep_talking')
    assert exercise.start_chat() == [SystemMessage(exercise.SYSTEM_PROMPT)]


def test_ex2_say_adds_two_messages(load, fake_model):
    exercise = load('ex2_keep_talking')
    model = fake_model('What do you want?')
    history = exercise.say(model, exercise.start_chat(), 'Hello')
    assert len(history) == 3, 'say() should add the HumanMessage and the reply'
    assert history[1] == HumanMessage('Hello')
    assert isinstance(history[2], AIMessage)
    assert history[2].text == 'What do you want?'


def test_ex2_say_sends_the_whole_history(load, fake_model):
    exercise = load('ex2_keep_talking')
    model = fake_model('What do you want?', 'You asked for a room.')
    history = exercise.say(model, exercise.start_chat(), 'I want a room')
    history = exercise.say(model, history, 'What did I ask for?')
    assert len(model.prompts) == 2
    second_prompt = model.prompts[1]
    assert [message.text for message in second_prompt] == [
        exercise.SYSTEM_PROMPT,
        'I want a room',
        'What do you want?',
        'What did I ask for?',
    ], 'the second call should send the whole history so far'
    assert history[-1].text == 'You asked for a room.'


def test_ex2_say_does_not_change_the_old_history(load, fake_model):
    exercise = load('ex2_keep_talking')
    history = exercise.start_chat()
    exercise.say(fake_model('Hm.'), history, 'Hello')
    assert len(history) == 1, "say() changed the list it was given. Build a new list instead."
