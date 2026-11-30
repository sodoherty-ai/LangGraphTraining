"""Tests for the inventory and adventure log capstone.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    ...

Or everything:

    uv run pytest
"""

import operator
import typing

import pytest
from langgraph.graph.state import CompiledStateGraph


@pytest.fixture
def adventure(capstone):
    return capstone('lanternfell.adventure')


def make_adventurer(**changes) -> dict:
    """A mage with 30 gold on turn 0. Pass keyword arguments to change any key."""
    adventurer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'staff': 1, 'potion': 2},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 0,
    }
    adventurer.update(changes)
    return adventurer


def node_state(verb: str, target: str = '', **changes) -> dict:
    """The state an action node sees after read_action has run."""
    return {'verb': verb, 'target': target, **make_adventurer(**changes)}


# ---------- Step 1: merge_counts ----------


def test_step1_adds_counts(adventure):
    result = adventure.merge_counts({'potion': 2, 'rope': 1}, {'potion': 1, 'torch': 1})
    assert result == {'potion': 3, 'rope': 1, 'torch': 1}


def test_step1_takes_away_and_removes_empty_items(adventure):
    assert adventure.merge_counts({'potion': 1, 'rope': 1}, {'potion': -1}) == {'rope': 1}


def test_step1_never_goes_below_zero(adventure):
    assert adventure.merge_counts({'potion': 1}, {'potion': -3}) == {}


def test_step1_works_from_empty(adventure):
    assert adventure.merge_counts({}, {'sword': 1}) == {'sword': 1}
    assert adventure.merge_counts({}, {}) == {}


def test_step1_does_not_change_its_inputs(adventure):
    current = {'potion': 2}
    update = {'potion': -1}
    adventure.merge_counts(current, update)
    assert current == {'potion': 2}
    assert update == {'potion': -1}


# ---------- Step 2: the reducers ----------


@pytest.mark.parametrize(
    'key, reducer_name',
    [('gold', 'add'), ('inventory', 'merge_counts'), ('log', 'add'), ('turn', 'add')],
)
def test_step2_key_has_its_reducer(adventure, key, reducer_name):
    hints = typing.get_type_hints(adventure.TurnState, include_extras=True)
    assert typing.get_origin(hints[key]) is typing.Annotated, f'{key} needs a reducer'
    expected = operator.add if reducer_name == 'add' else adventure.merge_counts
    assert hints[key].__metadata__[0] is expected


def test_step2_hp_has_no_reducer(adventure):
    hints = typing.get_type_hints(adventure.TurnState, include_extras=True)
    assert hints['hp'] is int


# ---------- Step 3: read_action ----------


def test_step3_splits_verb_and_target(adventure):
    assert adventure.read_action({'action': 'Buy  Potion'}) == {'verb': 'buy', 'target': 'potion'}


def test_step3_target_can_be_several_words(adventure):
    result = adventure.read_action({'action': 'use rusty key'})
    assert result == {'verb': 'use', 'target': 'rusty key'}


def test_step3_verb_on_its_own(adventure):
    assert adventure.read_action({'action': 'search'}) == {'verb': 'search', 'target': ''}


@pytest.mark.parametrize('action', ['dance', '', '   '])
def test_step3_unknown_verb_is_logged(adventure, action):
    result = adventure.read_action({'action': action})
    assert result['log'] == ["You don't know how to do that. Try buy, search, use or rest."]


# ---------- Step 4: buy ----------


def test_step4_ignores_other_verbs(adventure):
    assert adventure.buy(node_state('rest')) == {}


def test_step4_buys_and_returns_only_the_changes(adventure):
    assert adventure.buy(node_state('buy', 'potion')) == {
        'gold': -12,
        'inventory': {'potion': 1},
        'log': ['You buy a potion for 12 gold.'],
    }


def test_step4_not_enough_gold(adventure):
    result = adventure.buy(node_state('buy', 'rope', gold=7))
    assert result == {'log': ['You need 8 gold for a rope.']}


def test_step4_exactly_enough_gold(adventure):
    assert adventure.buy(node_state('buy', 'rope', gold=8))['gold'] == -8


def test_step4_not_for_sale(adventure):
    assert adventure.buy(node_state('buy', 'dragon')) == {'log': ['The shop has no dragon.']}


# ---------- Step 5: search ----------


def test_step5_ignores_other_verbs(adventure):
    assert adventure.search(node_state('buy', 'potion')) == {}


def test_step5_finds_gold(adventure):
    assert adventure.search(node_state('search', turn=0)) == {
        'gold': 10,
        'log': ['You find 10 gold.'],
    }


def test_step5_finds_an_item(adventure):
    assert adventure.search(node_state('search', turn=5)) == {
        'inventory': {'rusty key': 1},
        'log': ['You find a rusty key.'],
    }


def test_step5_finds_nothing(adventure):
    assert adventure.search(node_state('search', turn=2)) == {'log': ['You find nothing.']}


def test_step5_wraps_around(adventure):
    assert adventure.search(node_state('search', turn=7)) == adventure.search(
        node_state('search', turn=1)
    )


# ---------- Step 6: use_item ----------


def test_step6_ignores_other_verbs(adventure):
    assert adventure.use_item(node_state('search')) == {}


def test_step6_drink_a_potion(adventure):
    assert adventure.use_item(node_state('use', 'potion', hp=20)) == {
        'hp': 30,
        'inventory': {'potion': -1},
        'log': ['You drink a potion. (+10 HP)'],
    }


def test_step6_other_items_stay_in_the_bag(adventure):
    assert adventure.use_item(node_state('use', 'staff')) == {
        'log': ['You wave the staff around. Nothing happens.'],
    }


def test_step6_item_you_do_not_have(adventure):
    assert adventure.use_item(node_state('use', 'sword')) == {'log': ['You have no sword.']}


# ---------- Step 7: build_graph ----------


def test_step7_returns_a_compiled_graph(adventure):
    assert isinstance(adventure.build_graph(), CompiledStateGraph)


def test_step7_nodes_in_order(adventure):
    edges = {(edge.source, edge.target) for edge in adventure.build_graph().get_graph().edges}
    assert edges == {
        ('__start__', 'read_action'),
        ('read_action', 'buy'),
        ('buy', 'search'),
        ('search', 'use_item'),
        ('use_item', 'rest'),
        ('rest', 'end_turn'),
        ('end_turn', '__end__'),
    }


def test_step7_schemas(adventure):
    graph = adventure.build_graph()
    accepts = set(graph.get_input_jsonschema()['properties'])
    returns = set(graph.get_output_jsonschema()['properties'])
    assert accepts == {'action', 'hp', 'gold', 'inventory', 'log', 'turn'}
    assert returns == {'hp', 'gold', 'inventory', 'log', 'turn'}


def test_step7_a_whole_turn(adventure):
    result = adventure.build_graph().invoke({**make_adventurer(), 'action': 'buy potion'})
    assert result == make_adventurer(
        gold=18,
        inventory={'staff': 1, 'potion': 3},
        log=['Ada the Clever sets out from Lanternfell.', 'You buy a potion for 12 gold.'],
        turn=1,
    )


# ---------- Step 8: start_adventure and take_turn ----------


HERO = {'name': 'Ada', 'title': 'the Clever', 'hero_class': 'mage', 'hp': 18, 'gold': 44}


def test_step8_start_adventure(adventure):
    assert adventure.start_adventure(HERO) == {
        'hp': 18,
        'gold': 44,
        'inventory': {'staff': 1, 'potion': 2},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 0,
    }


def test_step8_starting_kit_is_a_copy(adventure):
    adventurer = adventure.start_adventure(HERO)
    adventurer['inventory']['potion'] = 99
    assert adventure.STARTING_KIT['mage'] == {'staff': 1, 'potion': 2}


def test_step8_several_turns(adventure):
    adventurer = adventure.start_adventure(HERO)
    for action in ['search', 'search', 'use potion', 'dance', 'rest']:
        adventurer = adventure.take_turn(adventurer, action)

    assert adventurer == {
        'hp': 30,
        'gold': 54,
        'inventory': {'staff': 1, 'potion': 2},
        'log': [
            'Ada the Clever sets out from Lanternfell.',
            'You find 10 gold.',
            'You find a potion.',
            'You drink a potion. (+10 HP)',
            "You don't know how to do that. Try buy, search, use or rest.",
            'You rest for a while. (+2 HP)',
        ],
        'turn': 5,
    }
