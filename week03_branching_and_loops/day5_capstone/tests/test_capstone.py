"""Tests for the explore-the-map capstone.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    ...

Or everything:

    uv run pytest
"""

import pytest
from langgraph.graph import END
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command


@pytest.fixture
def explore(capstone):
    return capstone('lanternfell.explore')


def make_explorer(**changes) -> dict:
    """An explorer at the North Gate on turn 0. Pass keyword arguments to change any key."""
    explorer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'potion': 1},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 0,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }
    explorer.update(changes)
    return explorer


def walk_state(route: list[str], **changes) -> dict:
    """The state the walk node sees, part way through a walk."""
    return {**make_explorer(**changes), 'route': route, 'wander_steps': 0}


# ---------- Step 1: route_action ----------


@pytest.mark.parametrize(
    'verb, node_name',
    [
        ('buy', 'buy'),
        ('search', 'search'),
        ('use', 'use_item'),
        ('rest', 'rest'),
        ('go', 'start_walk'),
        ('dance', 'not_understood'),
        ('', 'not_understood'),
    ],
)
def test_step1_route_action(explore, verb, node_name):
    assert explore.route_action({'verb': verb, 'target': ''}) == node_name


# ---------- Step 2: start_walk ----------


def test_step2_route_with_short_and_long_directions(explore):
    assert explore.start_walk({'target': 'n east e'}) == {
        'route': ['north', 'east', 'east'],
        'wander_steps': 0,
    }


def test_step2_unknown_words_are_kept(explore):
    assert explore.start_walk({'target': 'up'})['route'] == ['up']


def test_step2_no_route(explore):
    assert explore.start_walk({'target': ''}) == {
        'route': [],
        'wander_steps': 0,
        'log': ['Go where? Try go north, or go n e.'],
    }


# ---------- Step 3: walk ----------


def test_step3_walk_returns_a_command(explore):
    assert isinstance(explore.walk(walk_state([])), Command), 'walk should return a Command'


def test_step3_nothing_left_to_walk(explore):
    command = explore.walk(walk_state([]))
    assert command.goto == 'end_turn'


def test_step3_takes_one_step(explore):
    command = explore.walk(walk_state(['north', 'east']))
    assert command.goto == 'enter_room'
    assert command.update == {
        'room': 'wood',
        'route': ['east'],
        'log': ['You go north to the Whispering Wood.'],
    }


def test_step3_no_way_through(explore):
    command = explore.walk(walk_state(['west', 'north']))
    assert command.goto == 'end_turn'
    assert command.update == {'route': [], 'log': ["You can't go west from here."]}


def test_step3_locked_without_the_key(explore):
    command = explore.walk(walk_state(['east'], room='crypt'))
    assert command.goto == 'end_turn'
    assert command.update == {
        'route': [],
        'log': ['The way east is locked. You need a rusty key.'],
    }


def test_step3_locked_with_the_key(explore):
    command = explore.walk(walk_state(['east'], room='crypt', inventory={'rusty key': 1}))
    assert command.goto == 'enter_room'
    assert command.update['room'] == 'tower'


# ---------- Step 4: enter_room ----------


def test_step4_trap(explore):
    assert explore.enter_room(make_explorer(room='crypt', hp=20)) == {
        'hp': 14,
        'log': ['A trap! You lose 6 HP.'],
    }


def test_step4_item_the_first_time(explore):
    assert explore.enter_room(make_explorer(room='ruins')) == {
        'inventory': {'rusty key': 1},
        'found': ['ruins'],
        'log': ['You find a rusty key.'],
    }


def test_step4_item_only_once(explore):
    assert explore.enter_room(make_explorer(room='ruins', found=['ruins'])) == {}


def test_step4_nothing_here(explore):
    assert explore.enter_room(make_explorer(room='wood')) == {}


# ---------- Step 5: route_after_room ----------


@pytest.mark.parametrize(
    'room, hp, next_node',
    [
        ('wood', 20, 'walk'),
        ('tower', 20, 'escape'),
        ('maze', 20, 'wander'),
        ('crypt', 0, 'fall'),
        ('tower', -2, 'fall'),
    ],
)
def test_step5_route_after_room(explore, room, hp, next_node):
    assert explore.route_after_room(make_explorer(room=room, hp=hp)) == next_node


# ---------- Step 6: wander ----------


def test_step6_still_lost(explore):
    command = explore.wander(walk_state([], room='maze', turn=0))
    assert isinstance(command, Command), 'wander should return a Command'
    assert command.goto == 'wander'
    assert command.update == {'wander_steps': 1}


def test_step6_finds_the_way(explore):
    command = explore.wander(walk_state(['south'], room='maze', turn=11))
    assert command.goto == 'enter_room'
    assert command.update == {
        'room': 'tower',
        'route': [],
        'log': ['You find a way through the maze!'],
    }


# ---------- Step 7: build_graph ----------


def test_step7_returns_a_compiled_graph(explore):
    assert isinstance(explore.build_graph(), CompiledStateGraph)


def test_step7_edges(explore):
    edges = {(edge.source, edge.target) for edge in explore.build_graph().get_graph().edges}
    expected = {
        ('__start__', 'read_action'),
        ('read_action', 'start_walk'),
        ('read_action', 'not_understood'),
        ('read_action', 'use_item'),
        ('start_walk', 'walk'),
        ('walk', 'enter_room'),
        ('walk', 'end_turn'),
        ('enter_room', 'walk'),
        ('enter_room', 'wander'),
        ('enter_room', 'escape'),
        ('enter_room', 'fall'),
        ('wander', 'wander'),
        ('wander', 'enter_room'),
        ('buy', 'end_turn'),
        ('escape', 'end_turn'),
        ('fall', 'end_turn'),
        ('end_turn', '__end__'),
    }
    missing = expected - edges
    assert not missing, f'Missing edges: {missing}'


def test_step7_schemas(explore):
    graph = explore.build_graph()
    assert set(graph.get_output_jsonschema()['properties']) == {
        'hp',
        'gold',
        'inventory',
        'log',
        'turn',
        'room',
        'status',
        'found',
    }
    assert 'action' in graph.get_input_jsonschema()['properties']


def test_step7_a_walk_with_a_key_and_a_trap(explore):
    graph = explore.build_graph()
    result = graph.invoke({**make_explorer(), 'action': 'go n e n e'}, {'recursion_limit': 25})
    assert result['room'] == 'tower'
    assert result['status'] == 'escaped'
    assert result['hp'] == 14
    assert result['inventory'] == {'potion': 1, 'rusty key': 1}
    assert result['log'][1:] == [
        'You go north to the Whispering Wood.',
        'You go east to the Old Ruins.',
        'You find a rusty key.',
        'You go north to the Crypt.',
        'A trap! You lose 6 HP.',
        'You go east to the Watchtower.',
        explore.ESCAPED_LINE,
    ]
    assert result['turn'] == 1


def test_step7_old_actions_still_work(explore):
    result = explore.build_graph().invoke({**make_explorer(), 'action': 'buy torch'})
    assert result['gold'] == 25
    assert result['inventory'] == {'potion': 1, 'torch': 1}


def test_step7_a_fatal_trap(explore):
    graph = explore.build_graph()
    result = graph.invoke({**make_explorer(room='ruins', hp=5), 'action': 'go n s'})
    assert result['status'] == 'dead'
    assert result['room'] == 'crypt'
    assert result['log'][-1] == 'You fall, and your adventure ends here.'


# ---------- Step 8: start_exploring and take_turn ----------


def test_step8_start_exploring(explore):
    adventurer = {'hp': 18, 'gold': 44, 'inventory': {'staff': 1}, 'log': ['Hi.'], 'turn': 0}
    assert explore.start_exploring(adventurer) == {
        **adventurer,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }


def test_step8_through_the_maze(explore):
    result = explore.take_turn(make_explorer(room='wood', turn=0), 'go north')
    assert result['status'] == 'escaped'
    assert result['log'][-2:] == ['You find a way through the maze!', explore.ESCAPED_LINE]


def test_step8_lost_in_the_maze(explore):
    explorer = make_explorer(room='wood', turn=10)
    result = explore.take_turn(explorer, 'go north')
    assert result == {**explorer, 'log': explorer['log'] + [explore.LOST_LINE], 'turn': 11}
