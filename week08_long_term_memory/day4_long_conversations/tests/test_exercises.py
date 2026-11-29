"""Tests for day 4's exercises.

These use fake models, so they're free and need no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import AIMessage, HumanMessage

CONFIG = {'configurable': {'thread_id': 'test'}}


def say(graph, text, model, exercise):
    context = exercise.Context(model=model)
    return graph.invoke({'messages': [HumanMessage(text)]}, CONFIG, context=context)


def walk(turns):
    """A conversation of this many questions and answers."""
    messages = []
    for number in range(1, turns + 1):
        messages += [HumanMessage(f'Question {number}'), AIMessage(f'Answer {number}')]

    return messages


# ---------- Exercise 1: the gossip with a short memory ----------


def test_ex1_recent_keeps_a_short_conversation(load):
    exercise = load('ex1_the_short_memory')
    trimmed = exercise.recent(walk(1))
    assert [message.type for message in trimmed] == ['system', 'human', 'ai']
    assert trimmed[0].text == exercise.GOSSIP_PROMPT


def test_ex1_recent_keeps_the_end(load):
    exercise = load('ex1_the_short_memory')
    trimmed = exercise.recent(walk(5))
    assert len(trimmed) <= exercise.MAX_MESSAGES
    assert trimmed[0].text == exercise.GOSSIP_PROMPT, 'keep the system prompt'
    assert trimmed[1].type == 'human', "start on a question: start_on='human'"
    assert trimmed[-1].text == 'Answer 5', 'keep the newest messages'


def test_ex1_the_model_only_sees_the_end(load, fake_model):
    exercise = load('ex1_the_short_memory')
    graph = exercise.build_graph()
    model = fake_model(*[f'Rumour {number}' for number in range(1, 7)])
    for number in range(1, 7):
        result = say(graph, f'Hello {number}', model, exercise)

    assert len(result['messages']) == 12, 'the thread keeps every message'
    sent = model.prompts[-1]
    assert len(sent) <= exercise.MAX_MESSAGES, 'send the model recent(...), not everything'
    assert sent[0].type == 'system'
    assert sent[-1].text == 'Hello 6'


# ---------- Exercise 2: the ship's log ----------


def test_ex2_route_after_reply(load):
    exercise = load('ex2_the_ships_log')
    assert exercise.route_after_reply({'messages': walk(3), 'log': ''}) == '__end__'
    assert exercise.route_after_reply({'messages': walk(4), 'log': ''}) == 'write_log'


def test_ex2_short_conversations_are_not_logged(load, fake_model):
    exercise = load('ex2_the_ships_log')
    graph = exercise.build_graph()
    model = fake_model('Aye.', 'Aye aye.', 'Calm waters.')
    for number in range(3):
        result = say(graph, f'Hello {number}', model, exercise)

    assert len(result['messages']) == 6
    assert not result.get('log')


def test_ex2_old_messages_are_logged_and_removed(load, fake_model):
    exercise = load('ex2_the_ships_log')
    graph = exercise.build_graph()
    model = fake_model('One.', 'Two.', 'Three.', 'Four.', 'Ada crossed with a goat.')
    for number in range(1, 5):
        result = say(graph, f'Hello {number}', model, exercise)

    assert result['log'] == 'Ada crossed with a goat.'
    assert [message.text for message in result['messages']] == ['Hello 4', 'Four.'], (
        'remove all but the last KEEP messages with RemoveMessage'
    )
    system, written = model.prompts[-1]
    assert system.text == exercise.LOG_PROMPT
    assert written.text.splitlines()[:2] == ['human: Hello 1', 'ai: One.']
    assert written.text.splitlines()[-1] == 'ai: Three.', 'the last KEEP messages stay out'


def test_ex2_the_log_grows(load, fake_model):
    exercise = load('ex2_the_ships_log')
    graph = exercise.build_graph()
    replies = ['1.', '2.', '3.', '4.', 'Ada crossed.', '5.', '6.', '7.', 'Ada and Bram crossed.']
    model = fake_model(*replies, '8.')
    for number in range(1, 8):
        result = say(graph, f'Hello {number}', model, exercise)

    assert result['log'] == 'Ada and Bram crossed.'
    written = model.prompts[-1][-1].text
    assert written.startswith('The log so far: Ada crossed.\n\n'), 'pass the old log in too'
    say(graph, 'Who crossed?', model, exercise)
    assert 'Ada and Bram crossed.' in model.prompts[-1][0].text, 'the captain reads the log'
