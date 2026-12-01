"""Tests for day 4's exercises.

They need no server, no containers and no database: the gatekeeper's
functions are called directly, and the treasury runs with FastAPI's test
client and an InMemorySaver. From this day's folder:

    uv run pytest           # every exercise for today
    uv run pytest -k ex1    # just exercise 1
"""

import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from langgraph_sdk import Auth

KEYS = 'ada:open-sesame, brin:hazelnut-tea'

# ---------- Exercise 1: the gatekeeper ----------


@pytest.fixture
def gate(load, monkeypatch):
    monkeypatch.setenv('PLAYER_KEYS', KEYS)
    return load('ex1_the_gatekeeper')


def as_player(name: str) -> SimpleNamespace:
    """A stand-in for the server's AuthContext, for one player."""
    return SimpleNamespace(user=SimpleNamespace(identity=name))


def test_ex1_who_is_it(gate):
    assert asyncio.run(gate.who_is_it({b'x-player-key': b'open-sesame'})) == 'ada'
    assert asyncio.run(gate.who_is_it({b'x-player-key': b'hazelnut-tea'})) == 'brin'


def test_ex1_a_wrong_key_is_turned_away(gate):
    with pytest.raises(Auth.exceptions.HTTPException) as refused:
        asyncio.run(gate.who_is_it({b'x-player-key': b'let-me-in'}))

    assert refused.value.status_code == 401


def test_ex1_no_key_is_turned_away(gate):
    with pytest.raises(Auth.exceptions.HTTPException):
        asyncio.run(gate.who_is_it({}))


def test_ex1_own_threads_labels_new_threads(gate):
    value = {'metadata': {'slot': 'one'}}
    asyncio.run(gate.own_threads(as_player('ada'), value))
    assert value['metadata'] == {'slot': 'one', 'owner': 'ada'}


def test_ex1_own_threads_labels_a_thread_without_metadata(gate):
    value = {}
    asyncio.run(gate.own_threads(as_player('brin'), value))
    assert value['metadata'] == {'owner': 'brin'}


def test_ex1_own_threads_returns_the_filter(gate):
    assert asyncio.run(gate.own_threads(as_player('ada'), {})) == {'owner': 'ada'}


# ---------- Exercise 2: the treasury ----------


@pytest.fixture
def treasury(load):
    return load('ex2_the_treasury')


@pytest.fixture
def web(treasury):
    graph = treasury.build_graph(InMemorySaver())
    return TestClient(treasury.make_app(graph))


def test_ex2_deposit(web):
    response = web.post('/purses/ada/deposit', json={'coins': 5})
    assert response.status_code == 200
    assert response.json() == {'player': 'ada', 'coins': 5}


def test_ex2_deposits_add_up(web):
    web.post('/purses/ada/deposit', json={'coins': 5})
    assert web.post('/purses/ada/deposit', json={'coins': 3}).json()['coins'] == 8
    assert web.post('/purses/brin/deposit', json={'coins': 1}).json()['coins'] == 1


def test_ex2_purse(web):
    web.post('/purses/ada/deposit', json={'coins': 5})
    response = web.get('/purses/ada')
    assert response.status_code == 200
    assert response.json() == {'player': 'ada', 'coins': 5}


def test_ex2_no_purse(web):
    response = web.get('/purses/zed')
    assert response.status_code == 404
    assert response.json()['detail'] == 'zed has no purse'


def test_ex2_a_deposit_must_be_coins(web):
    assert web.post('/purses/ada/deposit', json={'coins': 0}).status_code == 422
    assert web.post('/purses/ada/deposit', json={'gold': 5}).status_code == 422
