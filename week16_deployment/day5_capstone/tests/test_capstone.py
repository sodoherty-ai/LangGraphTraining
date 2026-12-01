"""Tests for the week 16 capstone: Grafholt goes live.

They use a fake server, and a fake game master, so they need no model and
no server running. From week16_deployment/day5_capstone:

    uv run pytest               # your grafholt/
    uv run pytest -k step2      # just step 2
"""

import pytest


@pytest.fixture
def server(capstone, monkeypatch):
    module = capstone('grafholt.server')

    def fake_get_model():
        return 'the model'

    monkeypatch.setattr(module, 'get_model', fake_get_model)
    return module


@pytest.fixture
def moves(server, monkeypatch):
    """A fake game master: the action names the room the hero goes to.
    Every call is noted in the list it returns."""
    played = []

    def take_turn(explorer, action, model):
        played.append((dict(explorer), action, model))
        room = action.split()[-1]
        return {**explorer, 'room': room, 'turn': explorer['turn'] + 1}, f'You go to the {room}.'

    monkeypatch.setattr(server.game_master, 'take_turn', take_turn)
    return played


@pytest.fixture
def client(server, moves, fake_client):
    graphs = {
        'game': server.make_game(),
        'daily_quest': server.make_daily_quest(),
        'nightly_report': server.make_nightly_report(),
    }
    return fake_client(graphs, user='ada')


def post_quest(client, server, room: str) -> None:
    """Post today's quest, in a room the test chooses."""
    quest = {'date': server.today(), 'room': room, 'reward': 10, 'text': 'A quest.'}
    client.server.memory.put(('quests',), 'today', quest)


# ---------- Step 1: play a turn ----------


def test_step1_a_new_game(server, moves):
    result = server.play_turn({'action': 'go north to wood'})
    assert result['reply'] == 'You go to the wood.'
    assert result['explorer']['room'] == 'wood'
    explorer, action, model = moves[0]
    assert explorer == server.new_explorer(), 'a new save starts with new_explorer()'
    assert action == 'go north to wood'
    assert model == 'the model', 'pass get_model() to the game master'


def test_step1_carries_on(server, moves):
    saved = {**server.new_explorer(), 'room': 'ruins', 'gold': 3}
    result = server.play_turn({'action': 'go to crypt', 'explorer': saved})
    assert moves[0][0] == saved, 'carry on with the saved explorer'
    assert result['explorer']['gold'] == 3


# ---------- Step 2: the day's quest ----------


def test_step2_no_quest(client):
    reply = client.runs.wait(None, 'game', input={'action': 'go to wood'})['reply']
    assert reply == 'You go to the wood.'


def test_step2_quest_complete(client, server):
    post_quest(client, server, 'ruins')
    thread_id = client.threads.create()['thread_id']
    client.runs.wait(thread_id, 'game', input={'action': 'go to wood'})
    result = client.runs.wait(thread_id, 'game', input={'action': 'go to ruins'})
    assert result['reply'] == 'You go to the ruins. Quest complete! The elder pays you 10 gold.'
    assert result['explorer']['gold'] == server.START_GOLD + 10
    assert result['quests_done'] == [server.today()]


def test_step2_paid_only_once(client, server):
    post_quest(client, server, 'ruins')
    thread_id = client.threads.create()['thread_id']
    client.runs.wait(thread_id, 'game', input={'action': 'go to ruins'})
    result = client.runs.wait(thread_id, 'game', input={'action': 'stay in ruins'})
    assert result['reply'] == 'You go to the ruins.'
    assert result['explorer']['gold'] == server.START_GOLD + 10


def test_step2_yesterdays_quest_pays_nothing(client, server):
    quest = {'date': '2000-01-01', 'room': 'ruins', 'reward': 10, 'text': 'Old news.'}
    client.server.memory.put(('quests',), 'today', quest)
    result = client.runs.wait(None, 'game', input={'action': 'go to ruins'})
    assert result['explorer']['gold'] == server.START_GOLD


# ---------- Step 3: record the session ----------


def test_step3_turns_are_kept(client):
    thread_id = client.threads.create()['thread_id']
    client.runs.wait(thread_id, 'game', input={'action': 'go to wood'})
    result = client.runs.wait(thread_id, 'game', input={'action': 'go to ruins'})
    assert result['turns'] == [
        {'action': 'go to wood', 'reply': 'You go to the wood.', 'room': 'the Whispering Wood'},
        {'action': 'go to ruins', 'reply': 'You go to the ruins.', 'room': 'the Old Ruins'},
    ]


def test_step3_the_session_is_in_the_store(client):
    thread_id = client.threads.create()['thread_id']
    client.runs.wait(thread_id, 'game', input={'action': 'go to wood'})
    client.runs.wait(thread_id, 'game', input={'action': 'go to tower'})
    session = client.server.memory.get(('sessions',), thread_id)
    assert session is not None, "put the session under ('sessions',), keyed by the thread_id"
    assert session.value['player'] == 'ada', 'the player comes from langgraph_auth_user_id'
    assert session.value['hero'] == 'Ada of Grafholt'
    assert session.value['ending'] == 'quit'
    assert [turn['action'] for turn in session.value['turns']] == ['go to wood', 'go to tower']


def test_step3_a_guest_without_auth(server, moves, fake_client):
    client = fake_client({'game': server.make_game()})
    thread_id = client.threads.create()['thread_id']
    client.runs.wait(thread_id, 'game', input={'action': 'go to wood'})
    assert client.server.memory.get(('sessions',), thread_id).value['player'] == 'guest'


# ---------- Step 4: a save slot, and a turn ----------


@pytest.fixture
def online(capstone):
    return capstone('grafholt.online')


def test_step4_save_for(online, client):
    first = online.save_for(client, 'one')
    assert first, 'return the thread_id'
    assert client.threads.get(first)['metadata'] == {'slot': 'one'}
    assert online.save_for(client, 'two') != first
    assert online.save_for(client, 'one') == first, 'find the save again'


def test_step4_play_online(online, client, monkeypatch):
    sent = []
    real_wait = client.runs.wait

    def spy(*args, **kwargs):
        sent.append(kwargs)
        return real_wait(*args, **kwargs)

    monkeypatch.setattr(client.runs, 'wait', spy)
    thread_id = online.save_for(client, 'one')
    assert online.play_online(client, thread_id, 'go to wood') == 'You go to the wood.'
    assert sent[0].get('multitask_strategy') == 'reject', "turn away a second move: 'reject'"


# ---------- Step 5: the daily quest, and the nightly report ----------


def test_step5_schedule_daily_quest(online, client):
    cron_id = online.schedule_daily_quest(client)
    assert cron_id, 'return the cron_id'
    assert online.schedule_daily_quest(client) == cron_id
    assert client.calls.count('crons.create') == 1, 'never make a second cron'
    assert client.crons.search()[0]['schedule'] == '0 6 * * *'


def test_step5_the_cron_posts_a_quest(online, client, server):
    cron_id = online.schedule_daily_quest(client)
    client.crons.fire(cron_id)  # the fake runs it now, as the server would at dawn
    quest = client.store.get_item(('quests',), 'today')['value']
    assert quest['date'] == server.today()
    assert quest['room'] in server.QUEST_ROOMS


def test_step5_nightly_report(online, client, server, monkeypatch, capsys):
    reviewed = []

    def nightly(sessions, model):
        reviewed.append(sessions)
        return 'All is well in Grafholt.'

    monkeypatch.setattr(server.report, 'nightly', nightly)
    thread_id = online.save_for(client, 'one')
    online.play_online(client, thread_id, 'go to wood')

    assert online.nightly_report(client) == 'All is well in Grafholt.'
    assert 'runs.create' in client.calls, 'start a background run with runs.create()'
    assert 'The nightly report is running...' in capsys.readouterr().out
    assert reviewed[0][0]['player'] == 'ada'
