"""Tests for the live narration capstone.

These tests use fake models, or none at all, so they're free and need no
.env. Saves and memories stay in memory, so they never touch your own
files, and the web tests use FastAPI's TestClient, so no server starts.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    uv run pytest -k step3

Or everything:

    uv run pytest
"""

import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

TALE = 'You step into the Whispering Wood.'


@pytest.fixture
def live(capstone):
    return capstone('lanternfell.live')


def make_explorer(**changes) -> dict:
    """An explorer at the North Gate on turn 0. Pass keyword arguments to change any key."""
    explorer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'potion': 1, 'rope': 2},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 0,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }
    explorer.update(changes)
    return explorer


def started(live, slot='ada', **changes):
    """The turn graph, with a new game for Ada saved in the slot."""
    graph = live.build_graph(InMemorySaver(), InMemoryStore())
    start = {
        'explorer': make_explorer(**changes),
        'action': '',
        'reply': '',
        'hero': 'Ada',
        'summary': '',
        'story': [],
    }
    graph.update_state({'configurable': {'thread_id': slot}}, start, as_node='play_turn')
    return graph


def calls(*names) -> AIMessage:
    """A game master reply that calls these tools."""
    tool_calls = [
        {'name': name, 'args': {}, 'id': f'call_{index}'} for index, name in enumerate(names)
    ]
    return AIMessage(content='', tool_calls=tool_calls)


def kinds(items) -> list[str]:
    return [item['kind'] for item in items]


def words_of(items) -> str:
    return ''.join(item['text'] for item in items if item['kind'] == 'words')


# ---------- Step 1: say what's happening ----------


def run_announce(live, message) -> list:
    """Run announce on its own, catching what it sends."""
    sent = []
    runtime = Runtime(context=None, stream_writer=sent.append)
    result = live.announce({'messages': [message]}, runtime)
    assert result == {}, 'announce returns {}: the state does not change'
    return sent


def test_step1_announce_each_tool(live):
    sent = run_announce(live, calls('look', 'search'))
    assert sent == [live.PROGRESS['look'], live.PROGRESS['search']]


def test_step1_announce_an_unknown_tool(live):
    assert run_announce(live, calls('dance')) == [live.THINKING]


def test_step1_announce_runs_in_the_game(live, fake_model):
    graph = started(live)
    model = fake_model(calls('look'), TALE)
    items = list(
        graph.stream(
            {'action': 'look around'},
            {'configurable': {'thread_id': 'ada'}},
            context=live.Context(model=model),
            stream_mode='custom',
            subgraphs=True,
        )
    )
    assert [data for namespace, data in items] == [live.PROGRESS['look']]


# ---------- Step 2: the turn, as it happens ----------


def test_step2_words_come_one_piece_at_a_time(live, fake_model):
    items = list(live.turn_events(started(live), 'ada', {'action': 'north'}, fake_model(TALE)))
    assert words_of(items) == TALE
    assert kinds(items).count('words') > 1, "stream 'messages', so the words come as written"
    assert all(item['text'] for item in items if item['kind'] == 'words'), 'skip empty pieces'


def test_step2_progress_before_the_words(live, fake_model):
    model = fake_model(calls('look'), TALE)
    items = list(live.turn_events(started(live), 'ada', {'action': 'look'}, model))
    assert {'kind': 'progress', 'text': live.PROGRESS['look']} in items
    assert kinds(items).index('progress') < kinds(items).index('words')


def test_step2_the_reply_comes_last(live, fake_model):
    items = list(live.turn_events(started(live), 'ada', {'action': 'north'}, fake_model(TALE)))
    assert items, 'nothing was yielded'
    assert items[-1] == {'kind': 'reply', 'text': TALE}


def test_step2_only_the_game_masters_words(live, fake_model):
    # A long story is summarised after the turn. The summary is for the
    # game, so its words must not reach the player.
    graph = live.build_graph(InMemorySaver(), InMemoryStore())
    story = [f'The player: turn {number}\nThe game master: ok' for number in range(6)]
    start = {
        'explorer': make_explorer(),
        'action': '',
        'reply': '',
        'hero': 'Ada',
        'summary': '',
        'story': story,
    }
    graph.update_state({'configurable': {'thread_id': 'ada'}}, start, as_node='play_turn')
    model = fake_model(TALE, 'A secret summary.')
    items = list(live.turn_events(graph, 'ada', {'action': 'north'}, model))
    assert words_of(items) == TALE, "only stream words from the 'game_master' node"


def test_step2_a_question_comes_once(live, fake_model, tool_call):
    graph = started(live, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    items = list(live.turn_events(graph, 'ada', {'action': 'into the crypt'}, model))
    questions = [item for item in items if item['kind'] == 'question']
    assert len(questions) == 1, "only read the turn graph's own updates, where part['ns'] is empty"
    assert questions[0] == {
        'kind': 'question',
        'question': 'There is a trap in the Crypt. You will lose 6 HP. Go in anyway?',
        'choices': ['yes', 'no'],
    }


def test_step2_answering_carries_on(live, fake_model, tool_call):
    graph = started(live, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    list(live.turn_events(graph, 'ada', {'action': 'into the crypt'}, model))
    items = list(live.turn_events(graph, 'ada', Command(resume='yes'), model))
    assert words_of(items) == 'You step into the crypt.'
    assert (
        graph.get_state({'configurable': {'thread_id': 'ada'}}).values['explorer']['room']
        == 'crypt'
    )


def test_step2_without_a_model(live):
    items = list(live.turn_events(started(live), 'ada', {'action': 'go north'}, None))
    assert items == [{'kind': 'reply', 'text': 'You go north to the Whispering Wood.'}]


# ---------- Step 3: the web game ----------


def read_events(response) -> list[tuple[str, dict]]:
    """Turn the text of a server-sent events stream into (event, data) pairs."""
    assert response.status_code == 200, f'the route answered {response.status_code}'
    events = []
    for block in response.text.strip().split('\n\n'):
        fields = dict(line.split(': ', 1) for line in block.splitlines() if ': ' in line)
        if 'event' in fields:
            events.append((fields['event'], json.loads(fields['data'])))

    return events


def client(live, graph, model) -> TestClient:
    return TestClient(live.create_app(graph, graph.store, model))


def test_step3_send_turn(live, fake_model):
    events = list(live.send_turn(started(live), 'ada', {'action': 'north'}, fake_model(TALE)))
    assert events, 'nothing was yielded'
    assert ''.join(event.data['text'] for event in events if event.event == 'words') == TALE
    assert all(event.data['kind'] == event.event for event in events[:-1]), (
        "each event is named after its item's kind, with the item as its data"
    )
    assert events[-1].event == 'done', 'the last event is finished(graph, slot)'


def test_step3_play_route(live, fake_model):
    events = read_events(
        client(live, started(live), fake_model(TALE)).get('/play?slot=ada&action=north')
    )
    assert ''.join(data['text'] for event, data in events if event == 'words') == TALE
    assert events[-1] == (
        'done',
        {
            'status': 'You are at the North Gate. Ways out: north.\n'
            'HP 20 | Gold 30 | potion x1, rope x2',
            'over': False,
        },
    )


def test_step3_answer_route(live, fake_model, tool_call):
    graph = started(live, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    web = client(live, graph, model)
    events = read_events(web.get('/play?slot=ada&action=into the crypt'))
    assert [event for event, data in events] == ['progress', 'question', 'done']
    events = read_events(web.get('/answer?slot=ada&reply=yes'))
    assert ''.join(data['text'] for event, data in events if event == 'words') == (
        'You step into the crypt.'
    )
    assert 'the Crypt' in events[-1][1]['status']


def test_step3_play_without_a_model(live):
    events = read_events(client(live, started(live), None).get('/play?slot=ada&action=go north'))
    assert events[0] == ('reply', {'kind': 'reply', 'text': 'You go north to the Whispering Wood.'})


# ---------- Done for you, and still working ----------


def test_joining_a_new_game(live, fake_model):
    graph = live.build_graph(InMemorySaver(), InMemoryStore())
    web = client(live, graph, fake_model('Welcome, Ada!'))
    events = read_events(web.get('/join?slot=new&name=Ada&path=mage'))
    assert 'Welcome, Ada!' in events[0][1]['text']
    assert events[-1][0] == 'done'


def test_the_page(live):
    page = client(live, started(live), None).get('/')
    assert page.status_code == 200
    assert 'EventSource' in page.text
