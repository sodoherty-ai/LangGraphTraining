"""Tests for day 2's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import AIMessage, HumanMessage


# ---------- Exercise 1: places visited ----------


def test_ex1_adds_new_places_in_order(load):
    exercise = load('ex1_places_visited')
    assert exercise.add_unique(['gate', 'well'], ['well', 'tower', 'tower']) == [
        'gate',
        'well',
        'tower',
    ]


def test_ex1_empty_lists(load):
    exercise = load('ex1_places_visited')
    assert exercise.add_unique([], []) == []
    assert exercise.add_unique([], ['gate']) == ['gate']
    assert exercise.add_unique(['gate'], []) == ['gate']


def test_ex1_does_not_change_its_inputs(load):
    exercise = load('ex1_places_visited')
    current = ['gate']
    update = ['well']
    exercise.add_unique(current, update)
    assert current == ['gate']
    assert update == ['well']


def test_ex1_full_graph(load):
    exercise = load('ex1_places_visited')
    assert exercise.build_graph().invoke({}) == {'places': ['gate', 'well', 'tower']}


def test_ex1_input_goes_through_the_reducer(load):
    exercise = load('ex1_places_visited')
    result = exercise.build_graph().invoke({'places': ['tower', 'tower']})
    assert result == {'places': ['tower', 'gate', 'well']}


# ---------- Exercise 2: game settings ----------


def test_ex2_merges_and_removes(load):
    exercise = load('ex2_settings')
    current = {'music': 'on', 'volume': 'loud'}
    update = {'music': None, 'difficulty': 'hard'}
    assert exercise.merge_settings(current, update) == {'volume': 'loud', 'difficulty': 'hard'}


def test_ex2_update_wins(load):
    exercise = load('ex2_settings')
    assert exercise.merge_settings({'volume': 'loud'}, {'volume': 'quiet'}) == {'volume': 'quiet'}


def test_ex2_removing_a_missing_key_is_fine(load):
    exercise = load('ex2_settings')
    assert exercise.merge_settings({}, {'music': None}) == {}


def test_ex2_does_not_change_current(load):
    exercise = load('ex2_settings')
    current = {'music': 'on'}
    exercise.merge_settings(current, {'music': None})
    assert current == {'music': 'on'}


def test_ex2_full_graph(load):
    exercise = load('ex2_settings')
    result = exercise.build_graph().invoke({'settings': {'music': 'on', 'volume': 'loud'}})
    assert result == {'settings': {'volume': 'loud', 'difficulty': 'hard', 'sound': 'quiet'}}


# ---------- Exercise 3: an echo bot ----------


def test_ex3_echo_returns_one_new_message(load):
    exercise = load('ex3_echo_bot')
    update = exercise.echo({'messages': [HumanMessage('hello')]})
    assert list(update) == ['messages']
    assert len(update['messages']) == 1
    reply = update['messages'][0]
    assert isinstance(reply, AIMessage)
    assert reply.content == 'You said: hello'


def test_ex3_answers_the_newest_message(load):
    exercise = load('ex3_echo_bot')
    update = exercise.echo({'messages': [HumanMessage('first'), HumanMessage('second')]})
    assert update['messages'][0].content == 'You said: second'


def test_ex3_full_graph(load):
    exercise = load('ex3_echo_bot')
    result = exercise.build_graph().invoke({'messages': [('user', 'hello')]})
    contents = [message.content for message in result['messages']]
    assert contents == ['hello', 'You said: hello']
    assert isinstance(result['messages'][-1], AIMessage)
