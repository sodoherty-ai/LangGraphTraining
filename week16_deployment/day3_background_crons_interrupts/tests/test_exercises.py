"""Tests for day 3's exercises.

They use a fake server, so they need no server running. From this day's
folder:

    uv run pytest           # every exercise for today
    uv run pytest -k ex1    # just exercise 1
"""

import pytest


@pytest.fixture
def village(load, monkeypatch):
    module = load('village')
    monkeypatch.setattr(module, 'BAKE_SECONDS', 0)  # no waiting in tests
    return module


@pytest.fixture
def client(village, fake_client):
    return fake_client({'oven': village.make_oven(), 'ferry': village.make_ferry()})


# ---------- Exercise 1: the dawn bake ----------


@pytest.fixture
def dawn(load):
    return load('ex1_the_dawn_bake')


def test_ex1_bake_in_background(dawn, client, capsys):
    assert dawn.bake_in_background(client, 4) == 4
    assert dawn.bake_in_background(client, 2) == 6
    assert 'runs.create' in client.calls, 'start a background run with runs.create()'
    assert 'runs.join' in client.calls, 'wait for it with runs.join()'
    assert 'Serving customers meanwhile' in capsys.readouterr().out


def test_ex1_loaves_on_shelf(dawn, client):
    assert dawn.loaves_on_shelf(client) == 0, 'nothing baked yet'
    dawn.bake_in_background(client, 4)
    assert dawn.loaves_on_shelf(client) == 4


def test_ex1_schedule_dawn_bake(dawn, client):
    cron_id = dawn.schedule_dawn_bake(client)
    assert cron_id, 'return the cron_id'
    oven = client.assistants.search(graph_id='oven')[0]
    crons = client.crons.search(assistant_id=oven['assistant_id'])
    assert len(crons) == 1
    assert crons[0]['schedule'] == '0 5 * * *'
    assert crons[0]['payload']['input'] == {'loaves': 12}


def test_ex1_schedule_dawn_bake_only_once(dawn, client):
    first = dawn.schedule_dawn_bake(client)
    assert dawn.schedule_dawn_bake(client) == first
    assert client.calls.count('crons.create') == 1, 'never make a second cron'


def test_ex1_the_cron_bakes_a_dozen(dawn, client):
    cron_id = dawn.schedule_dawn_bake(client)
    client.crons.fire(cron_id)  # the fake runs it now, as the server would at dawn
    assert dawn.loaves_on_shelf(client) == 12


# ---------- Exercise 2: the ferryman ----------


@pytest.fixture
def ferryman(load):
    return load('ex2_the_ferryman')


def test_ex2_cross_and_pay(ferryman, client):
    questions = []

    def say_yes(question: str) -> str:
        questions.append(question)
        return 'yes'

    thread_id = client.threads.create()['thread_id']
    reply = ferryman.cross(client, thread_id, 'Ashby', say_yes)
    assert questions == ['The fare to Ashby is 2 copper. Will you pay it?']
    assert reply == 'Step aboard. We land at Ashby before the bell.'


def test_ex2_cross_and_refuse(ferryman, client):
    def say_no(question: str) -> str:
        return 'no'

    thread_id = client.threads.create()['thread_id']
    assert ferryman.cross(client, thread_id, 'Ashby', say_no).startswith(
        'Then you will have to swim'
    )


def test_ex2_waiting_question(ferryman, client):
    thread_id = client.threads.create()['thread_id']
    client.runs.wait(thread_id, 'ferry', input={'place': 'the far bank'})
    question = ferryman.waiting_question(client, thread_id)
    assert question == 'The fare to the far bank is 2 copper. Will you pay it?'


def test_ex2_nothing_waiting(ferryman, client):
    def say_yes(question: str) -> str:
        return 'yes'

    thread_id = client.threads.create()['thread_id']
    assert ferryman.waiting_question(client, thread_id) is None, 'a new thread waits for nothing'
    ferryman.cross(client, thread_id, 'Ashby', say_yes)
    assert ferryman.waiting_question(client, thread_id) is None, 'he got his answer'
