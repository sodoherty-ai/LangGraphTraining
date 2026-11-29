"""Tests for day 4's exercises.

These use fake models, so they're free and need no .env. They don't start
a real server either: FastAPI's TestClient sends requests straight to your
app, and hands back what it sent.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import json

from fastapi.testclient import TestClient

RIDDLE = 'What has a face but no eyes, and climbs the sky each night?'
VERDICT = 'Three silver coins? Fine, cross, and be quick about it.'


def read_events(response) -> list[tuple[str, str]]:
    """Turn the text of a server-sent events stream into (event, data) pairs."""
    assert response.status_code == 200, f'the route answered {response.status_code}'
    events = []
    for block in response.text.strip().split('\n\n'):
        fields = dict(line.split(': ', 1) for line in block.splitlines() if ': ' in line)
        if 'event' in fields:
            events.append((fields['event'], json.loads(fields.get('data', '""'))))

    return events


def words_of(events: list[tuple[str, str]]) -> str:
    return ''.join(data for event, data in events if event == 'words')


# ---------- Exercise 1: the riddle stone ----------


def riddle_client(exercise, model) -> TestClient:
    return TestClient(exercise.create_app(exercise.Context(model)))


def test_ex1_riddle_route_streams_the_words(load, fake_model):
    exercise = load('ex1_the_riddle_stone')
    events = read_events(riddle_client(exercise, fake_model(RIDDLE)).get('/riddle?topic=moon'))
    assert words_of(events) == RIDDLE
    word_events = [data for event, data in events if event == 'words']
    assert len(word_events) > 1, "use stream_mode='messages', so each piece is its own event"
    assert all(word_events), 'skip pieces whose text is empty'


def test_ex1_riddle_ends_with_done(load, fake_model):
    exercise = load('ex1_the_riddle_stone')
    events = read_events(riddle_client(exercise, fake_model(RIDDLE)).get('/riddle?topic=moon'))
    assert events, 'the route sent no events'
    assert events[-1] == ('done', ''), "the last event is ServerSentEvent(event='done', data='')"


def test_ex1_riddle_asks_about_the_topic(load, fake_model):
    exercise = load('ex1_the_riddle_stone')
    model = fake_model(RIDDLE)
    riddle_client(exercise, model).get('/riddle?topic=the moon')
    assert model.prompts, 'the model was never asked'
    assert model.prompts[0][-1].text == 'the moon'


# ---------- Exercise 2: the toll bridge ----------


def bridge_client(exercise, model) -> TestClient:
    return TestClient(exercise.create_app(exercise.Context(model)))


def test_ex2_cross_asks_the_question(load, fake_model):
    exercise = load('ex2_the_toll_bridge')
    events = read_events(bridge_client(exercise, fake_model(VERDICT)).get('/cross?thread=t1'))
    assert events == [('question', exercise.TOLL_QUESTION), ('done', '')]


def test_ex2_answer_streams_the_verdict(load, fake_model):
    exercise = load('ex2_the_toll_bridge')
    model = fake_model(VERDICT)
    client = bridge_client(exercise, model)
    client.get('/cross?thread=t1')
    events = read_events(client.get('/answer?thread=t1&reply=three silver coins'))
    assert words_of(events) == VERDICT
    assert len([event for event, data in events if event == 'words']) > 1, (
        "stream 'messages' too, so the verdict comes a piece at a time"
    )
    assert events[-1] == ('done', '')


def test_ex2_answer_resumes_with_the_reply(load, fake_model):
    exercise = load('ex2_the_toll_bridge')
    model = fake_model(VERDICT)
    client = bridge_client(exercise, model)
    client.get('/cross?thread=t1')
    client.get('/answer?thread=t1&reply=three silver coins')
    assert model.prompts, 'the troll never judged: resume with Command(resume=reply)'
    assert model.prompts[0][-1].text == 'three silver coins'


def test_ex2_each_thread_has_its_own_bridge(load, fake_model):
    exercise = load('ex2_the_toll_bridge')
    client = bridge_client(exercise, fake_model(VERDICT, VERDICT))
    client.get('/cross?thread=ada')
    client.get('/cross?thread=bram')
    events = read_events(client.get('/answer?thread=bram&reply=a song'))
    assert words_of(events) == VERDICT, 'use the thread from the address in the config'
