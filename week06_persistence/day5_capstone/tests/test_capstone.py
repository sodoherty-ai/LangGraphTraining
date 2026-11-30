"""Tests for the save, load and undo capstone.

These tests use fake models, or none at all, so they're free and need no
.env. Saves go in memory, or in a temporary folder (tmp_path), so they
never touch your own save file.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    ...

Or everything:

    uv run pytest
"""

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.runtime import Runtime


@pytest.fixture
def saves(capstone):
    return capstone('lanternfell.saves')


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


def config(slot):
    return {'configurable': {'thread_id': slot}}


def started(saves, slot='ada', **changes):
    """A graph with a new game saved in the slot. The graph state is set
    directly, so these tests don't depend on your new_game()."""
    graph = saves.build_graph(InMemorySaver())
    start = {'explorer': make_explorer(**changes), 'action': '', 'reply': ''}
    graph.update_state(config(slot), start, as_node='play_turn')
    return graph


def runtime_with(saves, model):
    return Runtime(context=saves.Context(model=model))


# ---------- Step 1: the turn graph ----------


def test_step1_play_turn_with_plain_commands(saves):
    state = {'explorer': make_explorer(), 'action': 'go north', 'reply': ''}
    update = saves.play_turn(state, runtime_with(saves, model=None))
    assert update['explorer']['room'] == 'wood'
    assert update['reply'] == 'You go north to the Whispering Wood.'


def test_step1_play_turn_with_the_game_master(saves, fake_model, tool_call, capsys):
    model = fake_model(tool_call('go', directions='north east'), 'You reach the ruins.')
    state = {'explorer': make_explorer(), 'action': 'to the ruins', 'reply': ''}
    update = saves.play_turn(state, runtime_with(saves, model=model))
    assert update['explorer']['room'] == 'ruins'
    assert update['reply'] == 'You reach the ruins.'
    assert '> go north east' in capsys.readouterr().out, 'pass show_steps=True'


def test_step1_graph_has_the_checkpointer_and_context(saves):
    checkpointer = InMemorySaver()
    graph = saves.build_graph(checkpointer)
    assert graph.checkpointer is checkpointer, 'compile with the checkpointer'
    assert 'play_turn' in graph.nodes
    assert graph.builder.context_schema is saves.Context


# ---------- Step 2: new game, load and play ----------


def test_step2_new_game_saves_without_playing(saves):
    graph = saves.build_graph(InMemorySaver())
    explorer = make_explorer()
    saves.new_game(graph, 'ada', explorer)
    snapshot = graph.get_state(config('ada'))
    assert snapshot.values['explorer'] == explorer
    assert snapshot.values['reply'] == 'Ada the Clever sets out from Lanternfell.'
    assert snapshot.next == (), "pass as_node='play_turn', so nothing is waiting to run"


def test_step2_load_an_empty_slot(saves):
    graph = saves.build_graph(InMemorySaver())
    assert saves.load_game(graph, 'nobody') is None


def test_step2_load_a_saved_game(saves):
    graph = started(saves, room='wood')
    assert saves.load_game(graph, 'ada')['room'] == 'wood'


def test_step2_play_carries_on_from_the_save(saves):
    graph = started(saves)
    assert saves.play(graph, 'ada', 'go north', None) == 'You go north to the Whispering Wood.'
    assert saves.play(graph, 'ada', 'go east', None).startswith('You go east to the Old Ruins.')
    assert saves.load_game(graph, 'ada')['room'] == 'ruins'


def test_step2_play_passes_the_model(saves, fake_model):
    graph = started(saves)
    model = fake_model('The mist swirls.')
    assert saves.play(graph, 'ada', 'look around', model) == 'The mist swirls.'
    assert model.prompts, 'pass context=Context(model=model)'


def test_step2_slots_are_separate(saves):
    graph = started(saves, slot='ada')
    saves.play(graph, 'ada', 'go north', None)
    assert saves.load_game(graph, 'bea') is None


# ---------- Step 3: undo ----------


def test_step3_undo_goes_back_one_turn(saves):
    graph = started(saves)
    saves.play(graph, 'ada', 'go north', None)
    saves.play(graph, 'ada', 'go east', None)
    assert saves.undo(graph, 'ada') == saves.BACK_IN_TIME
    explorer = saves.load_game(graph, 'ada')
    assert (explorer['room'], explorer['turn']) == ('wood', 1)
    assert 'rusty key' not in explorer['inventory'], 'the whole turn is taken back'


def test_step3_undo_twice(saves):
    graph = started(saves)
    saves.play(graph, 'ada', 'go north', None)
    saves.play(graph, 'ada', 'go east', None)
    saves.undo(graph, 'ada')
    saves.undo(graph, 'ada')
    assert saves.load_game(graph, 'ada')['room'] == 'gate'


def test_step3_play_on_after_undo(saves):
    graph = started(saves)
    saves.play(graph, 'ada', 'go north', None)
    saves.undo(graph, 'ada')
    saves.play(graph, 'ada', 'search', None)
    explorer = saves.load_game(graph, 'ada')
    assert (explorer['room'], explorer['turn']) == ('gate', 1)


def test_step3_undo_a_game_master_turn_with_several_actions(saves, fake_model, tool_call):
    graph = started(saves)
    model = fake_model(
        tool_call('go', directions='north'),
        tool_call('go', directions='east'),
        'You reach the ruins.',
    )
    saves.play(graph, 'ada', 'north, then east', model)
    assert saves.load_game(graph, 'ada')['turn'] == 2
    saves.undo(graph, 'ada')
    assert saves.load_game(graph, 'ada')['room'] == 'gate'


def test_step3_nothing_to_undo(saves):
    graph = started(saves)
    assert saves.undo(graph, 'ada') == saves.NOTHING_TO_UNDO
    assert saves.load_game(graph, 'ada') == make_explorer()


# ---------- Step 4: save slots on disk ----------


def test_step4_open_saves_uses_the_file(saves, tmp_path):
    path = tmp_path / 'saves.sqlite'
    checkpointer = saves.open_saves(str(path))
    assert isinstance(checkpointer, SqliteSaver)
    saves.new_game(saves.build_graph(checkpointer), 'ada', make_explorer())
    assert path.exists()


def test_step4_games_survive_a_restart(saves, tmp_path):
    path = str(tmp_path / 'saves.sqlite')
    graph = saves.build_graph(saves.open_saves(path))
    saves.new_game(graph, 'ada', make_explorer())
    saves.play(graph, 'ada', 'go north', None)

    # A brand new saver on the same file, as if the game had restarted.
    graph = saves.build_graph(saves.open_saves(path))
    assert saves.load_game(graph, 'ada')['room'] == 'wood'
    saves.undo(graph, 'ada')
    assert saves.load_game(graph, 'ada')['room'] == 'gate', 'undo works after a restart too'


def test_step4_lists_the_slots(saves):
    checkpointer = InMemorySaver()
    graph = saves.build_graph(checkpointer)
    assert saves.save_slots(checkpointer) == []
    for slot in ['zed', 'ada', 'mo']:
        saves.new_game(graph, slot, make_explorer())

    saves.play(graph, 'ada', 'go north', None)
    assert saves.save_slots(checkpointer) == ['ada', 'mo', 'zed']
