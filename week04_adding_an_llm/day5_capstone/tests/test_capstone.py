"""Tests for the narrator capstone.

These tests use fake models, so they're free and need no .env.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    ...

Or everything:

    uv run pytest
"""

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START
from langgraph.runtime import Runtime


@pytest.fixture
def narrator(capstone):
    return capstone('lanternfell.narrator')


def make_explorer(**changes) -> dict:
    """An explorer at the North Gate on turn 1. Pass keyword arguments to change any key."""
    explorer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'potion': 1},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 1,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }
    explorer.update(changes)
    return explorer


def runtime_with(narrator, model) -> Runtime:
    """The runtime argument a node gets, holding this model."""
    return Runtime(context=narrator.Context(model=model))


# ---------- Step 1: Action ----------


def test_step1_action_has_verb_and_target(narrator):
    fields = narrator.Action.model_fields
    assert set(fields) == {'verb', 'target'}
    for name, field in fields.items():
        assert field.description, f'give {name} a Field(description=...) for the model'


@pytest.mark.parametrize('verb', ['go', 'buy', 'search', 'use', 'rest', 'unknown'])
def test_step1_action_accepts_each_verb(narrator, verb):
    action = narrator.Action(verb=verb, target='x')
    assert (action.verb, action.target) == (verb, 'x')


def test_step1_action_rejects_other_verbs(narrator):
    with pytest.raises(ValueError):
        narrator.Action(verb='dance', target='')


def test_step1_target_defaults_to_empty(narrator):
    assert narrator.Action(verb='rest').target == ''


# ---------- Step 2: understand ----------


@pytest.mark.parametrize(
    'verb, target, command',
    [('go', 'north east', 'go north east'), ('buy', 'potion', 'buy potion'), ('rest', '', 'rest')],
)
def test_step2_command_from_the_action(narrator, fake_model, verb, target, command):
    model = fake_model(narrator.Action(verb=verb, target=target))
    state = {'explorer': make_explorer(), 'text': 'anything'}
    assert narrator.understand(state, runtime_with(narrator, model)) == {'command': command}


@pytest.mark.parametrize(
    'reply',
    [
        AIMessage('I have no idea what you mean.'),
        AIMessage('', tool_calls=[{'name': 'Action', 'args': {'verb': 'fly'}, 'id': '1'}]),
    ],
    ids=['text instead of an action', 'an unknown verb'],
)
def test_step2_a_bad_reply_is_unknown(narrator, fake_model, reply):
    state = {'explorer': make_explorer(), 'text': 'flap my arms'}
    result = narrator.understand(state, runtime_with(narrator, fake_model(reply)))
    assert result == {'command': 'unknown'}


def test_step2_prompt(narrator, fake_model):
    model = fake_model(narrator.Action(verb='go', target='north'))
    state = {'explorer': make_explorer(room='wood'), 'text': 'into the trees'}
    narrator.understand(state, runtime_with(narrator, model))
    system, human = model.prompts[0]
    assert isinstance(system, SystemMessage), 'send a SystemMessage first'
    assert system.content == narrator.UNDERSTAND_PROMPT.format(
        room='the Whispering Wood', exits='south, east, north'
    ), "fill in UNDERSTAND_PROMPT with the room's name, and its exits joined by ', '"
    assert isinstance(human, HumanMessage)
    assert human.content == 'into the trees', "then the player's text as a HumanMessage"


# ---------- Step 3: narrate ----------


def test_step3_narration_is_the_reply(narrator, fake_model):
    model = fake_model('  Mist curls around you as you walk north.\n')
    state = {'explorer': make_explorer(room='wood'), 'events': ['You go north.']}
    result = narrator.narrate(state, runtime_with(narrator, model))
    assert result == {'narration': 'Mist curls around you as you walk north.'}


def test_step3_prompt(narrator, fake_model):
    model = fake_model('Done.')
    events = ['You go north to the Whispering Wood.', 'You go east to the Old Ruins.']
    state = {'explorer': make_explorer(room='ruins'), 'events': events}
    narrator.narrate(state, runtime_with(narrator, model))
    system, human = model.prompts[0]
    assert isinstance(system, SystemMessage)
    assert system.content == narrator.NARRATOR_STYLE
    assert isinstance(human, HumanMessage)
    assert human.content == narrator.NARRATE_PROMPT.format(
        room='the Old Ruins', events='\n'.join(events)
    ), 'fill in NARRATE_PROMPT with the room name and the events, one per line'


# ---------- Step 4: build_graph ----------


def test_step4_graph_shape(narrator):
    graph = narrator.build_graph()
    edges = {(edge.source, edge.target) for edge in graph.get_graph().edges}
    assert edges == {
        (START, 'understand'),
        ('understand', 'play'),
        ('play', 'narrate'),
        ('narrate', END),
    }


def test_step4_context_and_retries(narrator):
    builder = narrator.build_graph().builder
    assert builder.context_schema is narrator.Context, 'add context_schema=Context'
    for node in ['understand', 'narrate']:
        policy = builder.nodes[node].retry_policy
        assert policy is not None, f'give {node} a RetryPolicy'
        assert policy.max_attempts == 3


def run_turn(narrator, model, explorer, text):
    graph = narrator.build_graph()
    return graph.invoke(
        {'explorer': explorer, 'text': text}, context=narrator.Context(model=model)
    )


def test_step4_a_whole_turn(narrator, fake_model):
    model = fake_model(narrator.Action(verb='go', target='north east'), 'Off you go.')
    result = run_turn(narrator, model, make_explorer(), 'head into the woods, then east')
    assert result['command'] == 'go north east'
    assert result['explorer']['room'] == 'ruins', 'the turn should be played by explore.py'
    assert result['events'] == [
        'You go north to the Whispering Wood.',
        'You go east to the Old Ruins.',
        'You find a rusty key.',
    ]
    assert result['narration'] == 'Off you go.'


def test_step4_the_model_cannot_open_a_locked_door(narrator, fake_model):
    model = fake_model(narrator.Action(verb='go', target='east'), 'The door holds.')
    result = run_turn(narrator, model, make_explorer(room='crypt'), 'smash through the east door')
    assert result['explorer']['room'] == 'crypt', 'explore.py decides, not the model'


def test_step4_retries_a_failed_call(narrator, fake_model):
    model = fake_model(
        ConnectionError('busy'), narrator.Action(verb='rest'), ConnectionError('busy'), 'Zzz.'
    )
    result = run_turn(narrator, model, make_explorer(), 'have a nap')
    assert result['narration'] == 'Zzz.'


def test_step4_take_turn(narrator, fake_model):
    model = fake_model(narrator.Action(verb='search'), 'You poke around.')
    explorer, narration = narrator.take_turn(make_explorer(), 'look around', model)
    assert explorer['turn'] == 2
    assert narration == 'You poke around.'


def test_step4_lost_in_the_maze_still_works(narrator, fake_model):
    model = fake_model(narrator.Action(verb='go', target='north'), 'The hedges close in.')
    result = run_turn(narrator, model, make_explorer(room='wood', turn=10), 'into the maze')
    assert result['events'][-1].startswith('You are lost in the maze')
