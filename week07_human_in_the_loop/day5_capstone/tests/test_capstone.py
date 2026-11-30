"""Tests for the game asks you capstone.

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

import sqlite3
from typing import TypedDict

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


@pytest.fixture
def choices(capstone):
    return capstone('lanternfell.choices')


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


def config(slot='ada'):
    return {'configurable': {'thread_id': slot}}


def started(choices, checkpointer=None, **changes):
    """The turn graph, with a new game saved in the slot 'ada'. The state is
    set directly, so these tests don't depend on week 6's new_game()."""
    graph = choices.build_graph(checkpointer or InMemorySaver())
    start = {'explorer': make_explorer(**changes), 'action': '', 'reply': ''}
    graph.update_state(config(), start, as_node='play_turn')
    return graph


def turn(choices, graph, action, model):
    """Play a turn straight through the graph, without your play()."""
    context = choices.Context(model=model)
    return graph.invoke({'action': action}, config(), context=context)


def resume(choices, graph, reply, model):
    """Answer a question straight through the graph, without your answer()."""
    context = choices.Context(model=model)
    return graph.invoke(Command(resume=reply), config(), context=context)


def asked(result):
    return result['__interrupt__'][0].value


def last_tool_result(model):
    """What the game master was told by the last tool it used."""
    return model.prompts[-1][-1].text


def open_file(path):
    """A SqliteSaver on a file, as week 6's open_saves() makes."""
    return SqliteSaver(sqlite3.connect(path, check_same_thread=False))


def explorer_now(graph):
    return graph.get_state(config()).values['explorer']


# ---------- Step 1: ask ----------


class WayState(TypedDict):
    way: str | None


def way_graph(choices):
    """A tiny graph whose only node asks which way to go, using your ask()."""

    def choose_way(state: WayState) -> dict:
        return {'way': choices.ask('Which way?', ['Left', 'Right'])}

    builder = StateGraph(WayState)
    builder.add_node(choose_way)
    builder.add_edge(START, 'choose_way')
    builder.add_edge('choose_way', END)
    return builder.compile(checkpointer=InMemorySaver())


def test_step1_ask_pauses_with_the_question_and_choices(choices):
    graph = way_graph(choices)
    result = graph.invoke({'way': ''}, config())
    assert '__interrupt__' in result, 'call interrupt() in ask()'
    assert asked(result) == {'question': 'Which way?', 'choices': ['Left', 'Right']}


def test_step1_ask_returns_the_choice_as_written(choices):
    graph = way_graph(choices)
    graph.invoke({'way': ''}, config())
    result = graph.invoke(Command(resume='  left '), config())
    assert result['way'] == 'Left', 'ignore case and spaces, and return the choice from the list'


def test_step1_ask_again_until_it_matches(choices):
    graph = way_graph(choices)
    graph.invoke({'way': ''}, config())
    result = graph.invoke(Command(resume='up'), config())
    assert asked(result) == {'question': 'Which way?', 'choices': ['Left', 'Right']}
    result = graph.invoke(Command(resume='RIGHT'), config())
    assert result['way'] == 'Right'


def test_step1_ask_gives_up_after_max_attempts(choices):
    graph = way_graph(choices)
    result = graph.invoke({'way': ''}, config())
    for answer in ['up', 'down', 'sideways']:
        result = graph.invoke(Command(resume=answer), config())

    assert '__interrupt__' not in result, f'stop asking after {choices.MAX_ATTEMPTS} answers'
    assert result['way'] is None, 'return None when no answer matched'


# ---------- Step 2: the tools that ask ----------


def test_step2_the_game_master_has_the_new_tools(choices, fake_model):
    graph = started(choices)
    model = fake_model('The mist swirls.')
    turn(choices, graph, 'look around', model)
    assert 'ask_player' in model.tool_names
    assert choices.CHOICE_TOOLS[1] is choices.go, 'the new go replaces week 5 go'


def test_step2_ask_player(choices, fake_model, tool_call):
    graph = started(choices)
    model = fake_model(
        tool_call('ask_player', question='Which way?', choices=['north', 'back']),
        'You head north.',
    )
    result = turn(choices, graph, 'which way?', model)
    assert '__interrupt__' in result, 'ask_player should use ask()'
    assert asked(result) == {'question': 'Which way?', 'choices': ['north', 'back']}
    result = resume(choices, graph, 'North', model)
    assert last_tool_result(model) == 'The player chose: north'
    assert result['reply'] == 'You head north.'


def test_step2_go_asks_before_a_trap(choices, fake_model, tool_call):
    graph = started(choices, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    result = turn(choices, graph, 'into the crypt', model)
    assert '__interrupt__' in result, 'go should ask before a trapped room'
    assert asked(result) == {
        'question': 'There is a trap in the Crypt. You will lose 6 HP. Go in anyway?',
        'choices': ['yes', 'no'],
    }
    assert explorer_now(graph)['room'] == 'ruins', 'nothing happens until the player answers'
    resume(choices, graph, 'yes', model)
    assert (explorer_now(graph)['room'], explorer_now(graph)['hp']) == ('crypt', 14)


def test_step2_no_means_the_hero_stays(choices, fake_model, tool_call):
    graph = started(choices, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You think better of it.')
    turn(choices, graph, 'into the crypt', model)
    resume(choices, graph, 'no', model)
    assert last_tool_result(model) == choices.STAYED_PUT
    assert (explorer_now(graph)['room'], explorer_now(graph)['hp']) == ('ruins', 20)


def test_step2_safe_routes_do_not_ask(choices, fake_model, tool_call):
    graph = started(choices)
    model = fake_model(tool_call('go', directions='north'), 'You reach the wood.')
    result = turn(choices, graph, 'go north', model)
    assert '__interrupt__' not in result
    assert explorer_now(graph)['room'] == 'wood'


def test_step2_one_question_at_a_time(choices, fake_model):
    graph = started(choices, room='ruins')
    both = AIMessage(
        content='',
        tool_calls=[
            {'name': 'ask_player', 'args': {'question': 'Sure?', 'choices': ['yes']}, 'id': 'a'},
            {'name': 'go', 'args': {'directions': 'north'}, 'id': 'b'},
        ],
    )
    model = fake_model(both, 'Done.')
    result = turn(choices, graph, 'go on', model)
    assert asked(result)['question'] == 'Sure?', 'only the first one may ask'
    resume(choices, graph, 'yes', model)
    results = [message.text for message in model.prompts[-1] if message.type == 'tool']
    assert results == ['The player chose: yes', choices.ONE_AT_A_TIME]
    assert explorer_now(graph)['room'] == 'ruins'


# ---------- Step 3: play and answer ----------


def test_step3_play_returns_the_reply(choices):
    graph = started(choices)
    assert choices.play(graph, 'ada', 'go north', None) == 'You go north to the Whispering Wood.'


def test_step3_play_returns_the_question(choices, fake_model, tool_call):
    graph = started(choices, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    shown = choices.play(graph, 'ada', 'into the crypt', model)
    assert shown == 'There is a trap in the Crypt. You will lose 6 HP. Go in anyway? (yes / no)'


def test_step3_answer_carries_on(choices, fake_model, tool_call):
    graph = started(choices, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    choices.play(graph, 'ada', 'into the crypt', model)
    assert choices.answer(graph, 'ada', 'maybe', model).endswith('(yes / no)'), 'asked again'
    assert choices.answer(graph, 'ada', 'yes', model) == 'You step into the crypt.'
    assert explorer_now(graph)['room'] == 'crypt'


# ---------- Step 4: a question that waits ----------


def test_step4_no_question_waiting(choices):
    graph = started(choices)
    assert choices.waiting_question(graph, 'ada') is None
    assert choices.waiting_question(graph, 'nobody') is None


def test_step4_reads_the_waiting_question(choices, fake_model, tool_call):
    graph = started(choices, room='ruins')
    model = fake_model(tool_call('go', directions='north'), 'You step into the crypt.')
    turn(choices, graph, 'into the crypt', model)
    question = choices.waiting_question(graph, 'ada')
    assert question == {
        'question': 'There is a trap in the Crypt. You will lose 6 HP. Go in anyway?',
        'choices': ['yes', 'no'],
    }


def test_step4_the_question_survives_a_restart(choices, fake_model, tool_call, tmp_path):
    path = str(tmp_path / 'saves.sqlite')
    graph = started(choices, open_file(path), room='ruins')
    turn(choices, graph, 'into the crypt', fake_model(tool_call('go', directions='north')))

    # A brand new saver on the same file, and a new model, as if the game had restarted.
    graph = choices.build_graph(open_file(path))
    assert choices.waiting_question(graph, 'ada')['choices'] == ['yes', 'no']
    result = resume(choices, graph, 'yes', fake_model('You brave the crypt.'))
    assert result['reply'] == 'You brave the crypt.'
    assert explorer_now(graph)['room'] == 'crypt'
