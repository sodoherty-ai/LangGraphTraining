"""Tests for the game master capstone.

These tests use fake models, so they're free and need no .env.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    ...

Or everything:

    uv run pytest
"""

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime


@pytest.fixture
def gm(capstone):
    return capstone('lanternfell.game_master')


def make_explorer(**changes) -> dict:
    """An explorer at the North Gate on turn 1. Pass keyword arguments to change any key."""
    explorer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'potion': 1, 'rope': 2},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 1,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }
    explorer.update(changes)
    return explorer


def run_tools(gm, explorer, *calls) -> dict:
    """Run only the tools node, as if the model had sent these tool calls.
    Each call is (name, args). Returns the state afterwards."""
    tool_calls = [
        {'name': name, 'args': args, 'id': f'call_{number}'}
        for number, (name, args) in enumerate(calls, start=1)
    ]
    builder = StateGraph(gm.GameState, context_schema=gm.Context)
    builder.add_node('tools', ToolNode(gm.TOOLS))
    builder.add_edge(START, 'tools')
    builder.add_edge('tools', END)
    start = {'explorer': explorer, 'messages': [AIMessage('', tool_calls=tool_calls)]}
    return builder.compile().invoke(start, context=gm.Context(model=None))


def tool_results(result) -> list[str]:
    return [message.text for message in result['messages'] if isinstance(message, ToolMessage)]


# ---------- Step 1: look ----------


def test_step1_look_is_a_tool(gm):
    assert isinstance(gm.look, BaseTool), 'put @tool above look()'
    assert gm.look.args == {}, 'the model never sees the runtime'


def test_step1_look(gm):
    result = run_tools(gm, make_explorer(), ('look', {}))
    assert tool_results(result)[0].splitlines() == [
        'The hero is at the North Gate. Ways out: north.',
        'HP 20, gold 30. Bag: potion x1, rope x2.',
        'The shop sells: torch (5 gold), rope (8 gold), potion (12 gold).',
    ]


def test_step1_look_somewhere_else(gm):
    explorer = make_explorer(room='tower', inventory={}, hp=3, gold=0)
    result = run_tools(gm, explorer, ('look', {}))
    assert tool_results(result)[0].splitlines()[:2] == [
        'The hero is at the Watchtower. Ways out: none.',
        'HP 3, gold 0. Bag: empty.',
    ]


def test_step1_look_changes_nothing(gm):
    explorer = make_explorer()
    result = run_tools(gm, explorer, ('look', {}))
    assert result['explorer'] == explorer


# ---------- Step 2: the action tools ----------

ACTION_ARGS = {'go': ['directions'], 'search': [], 'buy': ['item'], 'use': ['item'], 'rest': []}


def test_step2_tools_are_listed(gm):
    names = [game_tool.name for game_tool in gm.TOOLS]
    assert names == ['look', 'go', 'search', 'buy', 'use', 'rest']


@pytest.mark.parametrize('name', list(ACTION_ARGS))
def test_step2_each_action_is_a_tool(gm, name):
    game_tool = getattr(gm, name, None)
    assert isinstance(game_tool, BaseTool), f'write a {name} tool, with @tool'
    assert list(game_tool.args) == ACTION_ARGS[name], 'check the arguments, and keep the runtime'
    assert len(game_tool.description) > 15, f'give {name} a docstring for the model'


def test_step2_go(gm):
    result = run_tools(gm, make_explorer(), ('go', {'directions': 'north east'}))
    assert result['explorer']['room'] == 'ruins', 'go plays the move with explore.py'
    assert tool_results(result) == [
        'You go north to the Whispering Wood.\nYou go east to the Old Ruins.\nYou find a rusty key.'
    ]


@pytest.mark.parametrize(
    'name, args, check',
    [
        ('buy', {'item': 'torch'}, lambda explorer: explorer['inventory'].get('torch') == 1),
        ('use', {'item': 'potion'}, lambda explorer: 'potion' not in explorer['inventory']),
        ('rest', {}, lambda explorer: explorer['hp'] > 15),
        ('search', {}, lambda explorer: len(explorer['log']) == 2),
    ],
)
def test_step2_other_actions(gm, name, args, check):
    result = run_tools(gm, make_explorer(hp=15), (name, args))
    assert check(result['explorer']), f'{name} plays the right command'
    assert result['explorer']['turn'] == 2, 'each action is one turn of explore.py'


def test_step2_one_action_at_a_time(gm):
    result = run_tools(gm, make_explorer(), ('go', {'directions': 'north'}), ('search', {}))
    assert result['explorer']['room'] == 'wood'
    assert result['explorer']['turn'] == 2, 'only the first action is played'
    assert tool_results(result)[1].startswith('Not played')


# ---------- Step 3: game_master ----------


def test_step3_game_master(gm, fake_model):
    model = fake_model('Welcome, traveller.')
    state = {'explorer': make_explorer(), 'messages': [HumanMessage('Hello')]}
    result = gm.game_master(state, Runtime(context=gm.Context(model=model)))
    assert [message.text for message in result['messages']] == ['Welcome, traveller.']
    assert model.tool_names == ['look', 'go', 'search', 'buy', 'use', 'rest'], 'bind TOOLS'
    system, human = model.prompts[0]
    assert isinstance(system, SystemMessage) and system.text == gm.GAME_MASTER_PROMPT
    assert human.text == 'Hello'


# ---------- Step 4: build_graph ----------


def test_step4_shape(gm):
    builder = gm.build_graph().builder
    assert builder.context_schema is gm.Context, 'add context_schema=Context'
    assert set(builder.nodes) == {'game_master', 'tools'}
    assert 'tools_condition' in builder.branches.get('game_master', {}), 'use tools_condition'
    policy = builder.nodes['game_master'].retry_policy
    assert policy is not None and policy.max_attempts == 3, 'give game_master a RetryPolicy'


def test_step4_a_whole_turn(gm, fake_model, tool_call):
    model = fake_model(
        tool_call('look'),
        tool_call('go', directions='north east'),
        'Mist parts as you reach the Old Ruins, and a rusty key glints at your feet.',
    )
    explorer, reply = gm.take_turn(make_explorer(), 'head into the woods, then east', model)
    assert explorer['room'] == 'ruins'
    assert explorer['inventory']['rusty key'] == 1
    assert reply.startswith('Mist parts')
    assert len(model.prompts) == 3, 'after the tools, go back to the game master'


def test_step4_the_model_cannot_open_a_locked_door(gm, fake_model, tool_call):
    model = fake_model(tool_call('go', directions='east'), 'You smash through the door!')
    explorer, _ = gm.take_turn(make_explorer(room='crypt'), 'smash through the east door', model)
    assert explorer['room'] == 'crypt', 'explore.py decides, not the model'
    assert model.prompts[1][-1].text == 'The way east is locked. You need a rusty key.'


def test_step4_retries_a_failed_call(gm, fake_model):
    model = fake_model(ConnectionError('busy'), 'Hello again.')
    _, reply = gm.take_turn(make_explorer(), 'hello', model)
    assert reply == 'Hello again.'


def test_step4_a_game_master_that_never_stops(gm, fake_model, tool_call):
    model = fake_model(*[tool_call('look') for _ in range(20)])
    explorer = make_explorer()
    after, reply = gm.take_turn(explorer, 'look and look and look', model)
    assert (after, reply) == (explorer, gm.LOST_THREAD)


def test_step4_shows_each_action_as_it_happens(gm, fake_model, tool_call, capsys):
    model = fake_model(tool_call('look'), tool_call('go', directions='north'), 'Trees close in.')
    gm.take_turn(make_explorer(), 'into the woods', model, show_steps=True)
    printed = capsys.readouterr().out
    assert '> go north' in printed
    assert 'You go north' in printed
    assert 'The hero is at' not in printed, "look's answer isn't shown"
