"""Tests for day 3's exercises.

These use fake models, so they're free and need no .env. Each test is an
ordinary function that starts the async code with asyncio.run().

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import asyncio
import inspect
import time

import pytest
from langchain_core.messages import HumanMessage

WHISPER = 'Gold lies where the miller will not look.'


@pytest.fixture
def kitchen(load):
    exercise = load('ex1_the_three_tables')
    exercise.COOK_SECONDS = 0.3  # a short wait, so the tests stay quick
    return exercise


# ---------- Exercise 1: the three tables ----------


def test_ex1_cook_is_an_async_node(kitchen):
    assert inspect.iscoroutinefunction(kitchen.cook), 'write cook with async def'


def test_ex1_cook_serves_from_the_menu(kitchen):
    graph = kitchen.build_graph()
    result = asyncio.run(graph.ainvoke({'table': 2, 'asked_for': 'pie', 'served': ''}))
    assert result['served'] == 'Table 2: a slice of apple pie'


def test_ex1_cook_serves_water_for_anything_else(kitchen):
    graph = kitchen.build_graph()
    result = asyncio.run(graph.ainvoke({'table': 5, 'asked_for': 'dragon', 'served': ''}))
    assert result['served'] == 'Table 5: a cup of water'


def test_ex1_serve_all_keeps_the_tables_in_order(kitchen):
    served = asyncio.run(kitchen.serve_all(kitchen.build_graph(), ['stew', 'bread', 'pie']))
    assert served == [
        'Table 1: a bowl of rabbit stew',
        'Table 2: warm bread',
        'Table 3: a slice of apple pie',
    ]


def test_ex1_serve_all_cooks_at_the_same_time(kitchen):
    started = time.monotonic()
    served = asyncio.run(kitchen.serve_all(kitchen.build_graph(), ['stew', 'bread', 'pie', 'stew']))
    took = time.monotonic() - started
    assert len(served) == 4, 'every table is served'

    # Four dishes of 0.3 seconds each: about 1.2 seconds one after another,
    # about 0.3 seconds all at once.
    assert took < 0.8, (
        f'took {took:.1f} seconds: start every ainvoke() first, then gather them, '
        'and use await asyncio.sleep() in cook, not time.sleep()'
    )


# ---------- Exercise 2: the wishing well ----------


def test_ex2_whisper_is_an_async_node(load):
    exercise = load('ex2_the_wishing_well')
    assert inspect.iscoroutinefunction(exercise.whisper), 'write whisper with async def'


def test_ex2_whisper_asks_the_model(load, fake_model):
    exercise = load('ex2_the_wishing_well')
    model = fake_model(WHISPER)
    start = {'messages': [HumanMessage('I wish for gold.')]}
    result = asyncio.run(exercise.build_graph().ainvoke(start, context=exercise.Context(model)))
    assert result['messages'][-1].text == WHISPER
    assert model.prompts[0][0].text == exercise.WELL_PROMPT, 'the system prompt goes first'
    assert model.prompts[0][-1].text == 'I wish for gold.'


async def collect(exercise, model) -> list[str]:
    graph = exercise.build_graph()
    return [words async for words in exercise.listen(graph, 'Gold?', exercise.Context(model))]


def test_ex2_listen_streams_the_words(load, fake_model):
    exercise = load('ex2_the_wishing_well')
    pieces = asyncio.run(collect(exercise, fake_model(WHISPER)))
    assert ''.join(pieces) == WHISPER
    assert len(pieces) > 1, "use stream_mode='messages', so the words come one at a time"


def test_ex2_listen_skips_empty_pieces(load, fake_model):
    exercise = load('ex2_the_wishing_well')
    pieces = asyncio.run(collect(exercise, fake_model(WHISPER)))
    assert pieces, 'nothing was yielded'
    assert all(pieces), 'skip pieces whose text is empty'
