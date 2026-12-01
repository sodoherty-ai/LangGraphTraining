"""Tests for day 1's exercises.

These use fake models, or none at all, so they're free and need no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.pregel import _retry

from grafholt.tracing import Tracer, load_traces


class NoJitter:
    """Stands in for the random module inside LangGraph's retry code, so
    jitter adds no extra wait, and the tests stay quick."""

    def uniform(self, low: float, high: float) -> float:
        return 0.0


@pytest.fixture(autouse=True)
def quick_retries(monkeypatch):
    monkeypatch.setattr(_retry, 'random', NoJitter())


def used(tokens: int) -> dict:
    """The usage_metadata a real model sends with its reply."""
    return {'input_tokens': tokens - 10, 'output_tokens': 10, 'total_tokens': tokens}


# ---------- Exercise 1: the tally ----------


@pytest.fixture
def tally_exercise(load):
    return load('ex1_the_tally')


def ask_innkeeper(exercise, model, tally):
    graph = exercise.build_graph()
    question = {'messages': [HumanMessage('What does a room cost for two nights?')]}
    return graph.invoke(question, {'callbacks': [tally]}, context=exercise.Context(model))


def test_ex1_counts_model_calls(tally_exercise, fake_model, tool_call):
    tally = tally_exercise.Tally()
    model = fake_model(tool_call('room_price', nights=2), 'Six gold pieces, friend.')
    ask_innkeeper(tally_exercise, model, tally)
    assert tally.model_calls == 2, f'the innkeeper was called twice, not {tally.model_calls} times'


def test_ex1_counts_tool_calls_by_name(tally_exercise, fake_model, tool_call):
    tally = tally_exercise.Tally()
    model = fake_model(tool_call('room_price', nights=2), 'Six gold pieces, friend.')
    ask_innkeeper(tally_exercise, model, tally)
    assert tally.tool_calls == ['room_price']


def test_ex1_adds_up_tokens(tally_exercise, fake_model):
    tally = tally_exercise.Tally()
    asks_for_price = AIMessage(
        content='',
        tool_calls=[{'name': 'room_price', 'args': {'nights': 2}, 'id': 'call_1'}],
        usage_metadata=used(120),
    )
    answers = AIMessage(content='Six gold pieces, friend.', usage_metadata=used(80))
    ask_innkeeper(tally_exercise, fake_model(asks_for_price, answers), tally)
    assert tally.tokens == 200, f'120 tokens, then 80, make 200, not {tally.tokens}'


def test_ex1_no_usage_counts_nothing(tally_exercise, fake_model):
    tally = tally_exercise.Tally()
    ask_innkeeper(tally_exercise, fake_model('Three gold a night.'), tally)
    assert tally.tokens == 0, 'a reply with no usage_metadata adds no tokens'
    assert tally.model_calls == 1
    assert tally.tool_calls == []


def test_ex1_one_tally_for_many_runs(tally_exercise, fake_model, tool_call):
    tally = tally_exercise.Tally()
    model = fake_model(
        tool_call('room_price', nights=2), 'Six gold.', tool_call('room_price', nights=7), '21.'
    )
    ask_innkeeper(tally_exercise, model, tally)
    ask_innkeeper(tally_exercise, model, tally)
    assert tally.model_calls == 4
    assert tally.tool_calls == ['room_price', 'room_price']


# ---------- Exercise 2: the night watch ----------


@pytest.fixture
def watch(load, monkeypatch):
    exercise = load('ex2_the_night_watch')
    monkeypatch.setattr(exercise, 'WALK_SECONDS', 0.05)
    monkeypatch.setattr(exercise, 'GATE_SECONDS', 0.01)
    monkeypatch.setattr(exercise, 'STIFF_GATE_SECONDS', 0.2)
    return exercise


def test_ex2_watch_config(watch):
    tracer = Tracer()
    config = watch.watch_config(tracer, 'Brin')
    assert config.get('callbacks') == [tracer], 'the config needs the tracer in its callbacks'
    assert config.get('run_name') == 'night watch'
    assert config.get('metadata') == {'watchman': 'Brin'}


def run_watches(watch, tmp_path, nights) -> list[dict]:
    """Run some watches with the learner's config, save them, and read them back."""
    tracer = Tracer()
    graph = watch.build_graph()
    for watchman, night in nights:
        graph.invoke({'log': []}, watch.watch_config(tracer, watchman), context=night)

    logbook = tmp_path / 'logbook.jsonl'
    tracer.save(logbook)
    return load_traces(logbook)


def test_ex2_the_trace_is_labelled(watch, tmp_path):
    records = run_watches(watch, tmp_path, [('Brin', watch.Night()), ('Wren', watch.Night())])
    assert [record['name'] for record in records] == ['night watch', 'night watch']
    assert [record['metadata'] for record in records] == [
        {'watchman': 'Brin'},
        {'watchman': 'Wren'},
    ]


def test_ex2_slowest_step(watch, tmp_path):
    nights = [('Brin', watch.Night(stiff_gate=True)), ('Wren', watch.Night())]
    brin, wren = run_watches(watch, tmp_path, nights)
    assert watch.slowest_step(brin)['name'] == 'check_gate', 'the stiff gate was slowest'
    assert watch.slowest_step(wren)['name'] == 'walk_walls', 'on a quiet night, walking is'


def test_ex2_slowest_step_looks_only_at_nodes(watch):
    record = {
        'spans': [
            {'kind': 'graph', 'name': 'night watch', 'seconds': 9.0, 'error': ''},
            {'kind': 'node', 'name': 'walk_walls', 'seconds': 0.5, 'error': ''},
            {'kind': 'node', 'name': 'check_gate', 'seconds': 0.2, 'error': ''},
        ]
    }
    assert watch.slowest_step(record)['name'] == 'walk_walls', 'the whole graph is not a step'


def test_ex2_failed_steps(watch, tmp_path):
    nights = [('Brin', watch.Night(sticky_lock=1, rope_snaps=True)), ('Wren', watch.Night())]
    brin, wren = run_watches(watch, tmp_path, nights)
    assert watch.failed_steps(brin) == [
        'check_gate: StuckLock: the lock sticks',
        'ring_bell: SnappedRope: the bell rope snaps',
    ]
    assert watch.failed_steps(wren) == []
