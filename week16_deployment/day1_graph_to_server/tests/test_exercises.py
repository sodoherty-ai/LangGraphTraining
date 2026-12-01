"""Tests for day 1's exercises.

They use a fake model, and a fake server, so they're free, and need no
.env and no server running. From this day's folder:

    uv run pytest           # every exercise for today
    uv run pytest -k ex1    # just exercise 1
"""

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]

# ---------- Exercise 1: serve the baker ----------


@pytest.fixture
def baker(load):
    return load('ex1_the_baker')


def test_ex1_make_graph_uses_get_model(baker, fake_model, monkeypatch):
    model = fake_model('Two loaves come to 4 copper.')

    def get_fake_model():
        return model

    monkeypatch.setattr(baker, 'get_model', get_fake_model)
    graph = baker.make_graph()
    assert graph is not None, 'make_graph() should return the compiled graph'
    result = graph.invoke({'order': 'Two loaves.'})
    assert result['reply'] == 'Two loaves come to 4 copper.'


def test_ex1_langgraph_json_names_the_baker(baker):
    path = Path(baker.__file__).with_name('langgraph.json')
    config = json.loads(path.read_text())
    assert config.get('graphs') == {'baker': './ex1_the_baker.py:make_graph'}


def test_ex1_langgraph_json_reads_the_env_file(baker):
    path = Path(baker.__file__).with_name('langgraph.json')
    config = json.loads(path.read_text())
    assert 'env' in config, 'add "env" to langgraph.json'
    env_file = (path.parent / config['env']).resolve()
    assert env_file == REPO_ROOT / '.env', 'the .env file at the top of the repo'


# ---------- Exercise 2: order from the baker ----------


@pytest.fixture
def order(load):
    return load('ex2_the_order')


@pytest.fixture
def client(baker, fake_model, fake_client):
    model = fake_model('That is 4 copper.', 'That is 3 copper more.')
    return fake_client({'baker': baker.build_graph(model)})


def test_ex2_open_tab(order, client):
    thread_id = order.open_tab(client)
    assert thread_id, 'open_tab() should return the new thread_id'
    assert client.calls == ['threads.create']


def test_ex2_place_order(order, client):
    thread_id = order.open_tab(client)
    assert order.place_order(client, thread_id, 'Two loaves.') == 'That is 4 copper.'
    assert 'runs.wait' in client.calls


def test_ex2_orders_so_far(order, client):
    thread_id = order.open_tab(client)
    order.place_order(client, thread_id, 'Two loaves.')
    order.place_order(client, thread_id, 'A honey cake.')
    assert order.orders_so_far(client, thread_id) == ['Two loaves.', 'A honey cake.']


def test_ex2_each_tab_is_its_own(order, client):
    first = order.open_tab(client)
    second = order.open_tab(client)
    order.place_order(client, first, 'Two loaves.')
    order.place_order(client, second, 'A honey cake.')
    assert order.orders_so_far(client, second) == ['A honey cake.']
