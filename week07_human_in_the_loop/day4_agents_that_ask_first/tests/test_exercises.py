"""Tests for day 4's exercises.

These use fake models, so they're free and need no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

CONFIG = {'configurable': {'thread_id': 'test'}}


def ask(agent, text):
    return agent.invoke({'messages': [HumanMessage(text)]}, CONFIG)


def tool_results(result):
    return [message.text for message in result['messages'] if message.type == 'tool']


# ---------- Exercise 1: the smithy ----------


def test_ex1_build_agent_has_the_checkpointer(load, fake_model):
    exercise = load('ex1_the_smithy')
    checkpointer = InMemorySaver()
    agent = exercise.build_agent(fake_model('Hello.'), checkpointer)
    assert agent.checkpointer is checkpointer, 'pass checkpointer= to create_agent()'


def test_ex1_cheap_work_goes_ahead(load, fake_model, tool_call):
    exercise = load('ex1_the_smithy')
    model = fake_model(tool_call('forge', item='horseshoe'), 'Here you are.')
    result = ask(exercise.build_agent(model, InMemorySaver()), 'A horseshoe')
    assert '__interrupt__' not in result, "don't ask about cheap items"
    assert tool_results(result) == ['The smith forges a horseshoe for 5 gold.']


def test_ex1_unknown_items(load, fake_model, tool_call):
    exercise = load('ex1_the_smithy')
    model = fake_model(tool_call('forge', item='teapot'), 'Sorry.')
    result = ask(exercise.build_agent(model, InMemorySaver()), 'A teapot')
    assert tool_results(result) == ['The smith does not make a teapot.']


def test_ex1_costly_work_asks_first(load, fake_model, tool_call):
    exercise = load('ex1_the_smithy')
    model = fake_model(tool_call('forge', item='sword'), 'Here is your sword.')
    agent = exercise.build_agent(model, InMemorySaver())
    result = ask(agent, 'A sword')
    assert '__interrupt__' in result, 'call interrupt() for items over ASK_ABOVE'
    assert result['__interrupt__'][0].value == 'A sword costs 40 gold. Shall the smith forge it?'
    result = agent.invoke(Command(resume='yes'), CONFIG)
    assert tool_results(result) == ['The smith forges a sword for 40 gold.']
    assert result['messages'][-1].text == 'Here is your sword.'


def test_ex1_no_means_no(load, fake_model, tool_call):
    exercise = load('ex1_the_smithy')
    model = fake_model(tool_call('forge', item='shield'), 'Maybe next time.')
    agent = exercise.build_agent(model, InMemorySaver())
    ask(agent, 'A shield')
    result = agent.invoke(Command(resume='no'), CONFIG)
    assert tool_results(result) == ['The customer changed their mind. No shield was forged.']


# ---------- Exercise 2: watch the scout ----------


def scout_run(exercise, fake_model, tool_call):
    model = fake_model(
        tool_call('scout', direction='east'),
        tool_call('scout', direction='north'),
        'There is a camp to the east.',
    )
    agent = exercise.build_agent(model, InMemorySaver())
    ask(agent, 'Anyone nearby?')
    return agent


def test_ex2_pauses_before_the_tools(load, fake_model, tool_call):
    exercise = load('ex2_watch_the_scout')
    agent = scout_run(exercise, fake_model, tool_call)
    assert agent.get_state(CONFIG).next == ('tools',), "pass interrupt_before=['tools']"


def test_ex2_waiting_calls(load, fake_model, tool_call):
    exercise = load('ex2_watch_the_scout')
    agent = scout_run(exercise, fake_model, tool_call)
    assert exercise.waiting_calls(agent, CONFIG) == ['scout east']


def test_ex2_step_runs_to_the_next_pause(load, fake_model, tool_call):
    exercise = load('ex2_watch_the_scout')
    agent = scout_run(exercise, fake_model, tool_call)
    assert exercise.step(agent, CONFIG) == ['scout north']
    assert exercise.step(agent, CONFIG) == [], 'finished, so nothing is waiting'
    final = agent.get_state(CONFIG).values['messages']
    assert final[-1].text == 'There is a camp to the east.'
    assert tool_results({'messages': final}) == [
        'To the east: smoke from a camp.',
        'To the north: a broken bridge.',
    ]


def test_ex2_nothing_waiting_on_a_new_thread(load, fake_model):
    exercise = load('ex2_watch_the_scout')
    agent = exercise.build_agent(fake_model('Hello.'), InMemorySaver())
    assert exercise.waiting_calls(agent, CONFIG) == []
