"""Tests for day 2's exercises.

These use fake models, or none at all, so they're free and need no .env.
The clerks in exercise 2 work at the same time and finish in any order,
so their fake model picks each reply by the words of the petition it's
asked about, instead of handing out replies in turn.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.runtime import Runtime
from langgraph.types import Send

# ---------- Exercise 1: the lamplighters ----------


def test_ex1_the_router(load):
    exercise = load('ex1_the_lamplighters')
    sends = exercise.route_lamplighters({'streets': {'Mill Lane': 3, 'Gate Street': 8}})
    assert sends == [
        Send('lamplighter', {'street': 'Mill Lane', 'lamps': 3}),
        Send('lamplighter', {'street': 'Gate Street', 'lamps': 8}),
    ]


def test_ex1_no_streets(load):
    exercise = load('ex1_the_lamplighters')
    assert exercise.route_lamplighters({'streets': {}}) == 'count', (
        "with no streets, there's nothing to Send: go straight to count"
    )


def test_ex1_every_street_is_lit(load):
    exercise = load('ex1_the_lamplighters')
    result = exercise.build_graph().invoke({'streets': exercise.STREETS, 'lit': 0, 'done': []})
    assert result['lit'] == 21
    assert result['summary'] == '21 lamps lit, on Chapel Walk, Gate Street, Market Row, Mill Lane.'


def test_ex1_a_night_with_no_streets(load):
    exercise = load('ex1_the_lamplighters')
    result = exercise.build_graph().invoke({'streets': {}, 'lit': 0, 'done': []})
    assert result['summary'] == 'No streets to light tonight.', (
        "add the conditional edge from dusk, with the list ['lamplighter', 'count']"
    )


# ---------- Exercise 2: the petitions ----------


def test_ex2_the_router(load):
    exercise = load('ex2_the_petitions')
    sends = exercise.route_petitions({'petitions': ['Fix the bridge.', 'More pies.']})
    assert sends == [
        Send('read_petition', {'text': 'Fix the bridge.'}),
        Send('read_petition', {'text': 'More pies.'}),
    ]
    assert exercise.route_petitions({'petitions': []}) == 'agenda'


def test_ex2_reading_one_petition(load, fake_model):
    exercise = load('ex2_the_petitions')
    model = fake_model(exercise.Reading(topic='roads', urgent=True))
    runtime = Runtime(context=exercise.Context(model=model))
    update = exercise.read_petition({'text': 'The bridge is broken.'}, runtime)
    assert update == {
        'readings': [{'text': 'The bridge is broken.', 'topic': 'roads', 'urgent': True}]
    }
    prompt = model.prompts[0]
    assert [message.type for message in prompt] == ['system', 'human']
    assert prompt[0].text == exercise.CLERK_PROMPT
    assert prompt[1].text == 'The bridge is broken.'


def test_ex2_a_bad_reply_is_not_fatal(load, fake_model):
    exercise = load('ex2_the_petitions')
    model = fake_model('I think it is about roads?')
    runtime = Runtime(context=exercise.Context(model=model))
    update = exercise.read_petition({'text': 'The bridge is broken.'}, runtime)
    assert update['readings'][0]['topic'] == 'other', (
        "when 'parsed' is None, fall back to Reading(topic='other', urgent=False)"
    )


def test_ex2_the_whole_council(load, fake_model_for):
    exercise = load('ex2_the_petitions')
    model = fake_model_for(
        {
            'bridge': exercise.Reading(topic='roads', urgent=True),
            'pie': exercise.Reading(topic='other', urgent=False),
            'Wolves': exercise.Reading(topic='safety', urgent=True),
            'cider': exercise.Reading(topic='taxes', urgent=False),
        }
    )
    result = exercise.build_graph().invoke(
        {'petitions': exercise.PETITIONS, 'readings': []}, context=exercise.Context(model=model)
    )
    assert len(model.prompts) == 4, 'one model call for each petition'
    lines = result['agenda'].splitlines()
    assert lines[0].startswith('1. URGENT [roads]')
    assert lines[1].startswith('2. URGENT [safety]')
    assert lines[3].startswith('4. [taxes]')


def test_ex2_no_petitions(load, fake_model):
    exercise = load('ex2_the_petitions')
    result = exercise.build_graph().invoke(
        {'petitions': [], 'readings': []}, context=exercise.Context(model=fake_model())
    )
    assert result['agenda'] == 'No petitions today.'
