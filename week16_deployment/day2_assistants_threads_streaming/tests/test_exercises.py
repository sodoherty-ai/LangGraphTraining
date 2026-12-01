"""Tests for day 2's exercises.

They use a fake model, and a fake server, so they're free, and need no
.env and no server running. From this day's folder:

    uv run pytest           # every exercise for today
    uv run pytest -k ex1    # just exercise 1
"""

import pytest

# ---------- Exercise 1: the guest book ----------


@pytest.fixture
def inn(load):
    return load('inn')


@pytest.fixture
def guest_book(load):
    return load('ex1_the_guest_book')


def test_ex1_thread_for_makes_a_thread(guest_book, inn, fake_model, fake_client):
    client = fake_client({'innkeeper': inn.build_innkeeper(fake_model())})
    thread_id = guest_book.thread_for(client, 'Ada')
    assert thread_id, 'thread_for() should return the thread_id'
    thread = client.threads.get(thread_id)
    assert thread['metadata'] == {'guest': 'Ada'}, "label the thread with {'guest': guest}"


def test_ex1_thread_for_finds_it_again(guest_book, inn, fake_model, fake_client):
    client = fake_client({'innkeeper': inn.build_innkeeper(fake_model())})
    first = guest_book.thread_for(client, 'Ada')
    guest_book.thread_for(client, 'Brin')
    assert guest_book.thread_for(client, 'Ada') == first
    assert len(client.threads.search()) == 2, 'one thread per guest'


def test_ex1_visit(guest_book, inn, fake_model, fake_client):
    model = fake_model('Welcome, Ada!', 'Hello, Brin!', 'Welcome back, Ada!')
    client = fake_client({'innkeeper': inn.build_innkeeper(model)})
    assert guest_book.visit(client, 'Ada', 'Good evening!') == 'Welcome, Ada!'
    guest_book.visit(client, 'Brin', 'Cider, please.')
    assert guest_book.visit(client, 'Ada', 'Hello again!') == 'Welcome back, Ada!'

    ada = guest_book.thread_for(client, 'Ada')
    assert client.threads.get_state(ada)['values']['visits'] == 2
    assert 'first visit' in model.prompts[0][0].text
    assert 'welcome them back' in model.prompts[2][0].text


# ---------- Exercise 2: the bard's voices ----------


@pytest.fixture
def bard(load):
    return load('ex2_the_bard')


def test_ex2_assistant_for_makes_one(bard, inn, fake_model, fake_client):
    client = fake_client({'bard': inn.build_bard(fake_model())})
    assistant_id = bard.assistant_for(client, 'merry', 'merry, bouncing')
    assistant = client.assistants.get(assistant_id)
    assert assistant['name'] == 'merry'
    assert assistant['graph_id'] == 'bard'
    assert assistant['context'] == {'style': 'merry, bouncing'}


def test_ex2_assistant_for_reuses_it(bard, inn, fake_model, fake_client):
    client = fake_client({'bard': inn.build_bard(fake_model())})
    first = bard.assistant_for(client, 'merry', 'merry, bouncing')
    assert bard.assistant_for(client, 'merry', 'merry, bouncing') == first
    assert client.calls.count('assistants.create') == 1, 'make it only once'


def test_ex2_sing(bard, inn, fake_model, fake_client, capsys):
    model = fake_model('ale, tale', 'Oh the cider ran dry...')
    client = fake_client({'bard': inn.build_bard(model)})
    assistant_id = bard.assistant_for(client, 'mournful', 'slow, mournful')
    assert bard.sing(client, assistant_id, 'no cider') == 'Oh the cider ran dry...'
    assert 'runs.stream' in client.calls, 'stream the run'
    assert capsys.readouterr().out == '  (find_rhyme done)\n  (sing done)\n'
    assert 'slow, mournful voice' in model.prompts[1][0].text, "use the assistant's voice"
