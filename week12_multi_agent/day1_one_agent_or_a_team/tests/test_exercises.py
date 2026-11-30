"""Tests for day 1's exercises.

These use fake models, so they're free and need no .env. One fake plays
every part: the supervisor and the workers take its replies in turn.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import HumanMessage
from langgraph.graph import END


def spoken(result) -> list[tuple[str, str]]:
    """Who said what: every AI message with words, as (name, words)."""
    return [(m.name, m.text) for m in result['messages'] if m.type == 'ai' and m.text]


# ---------- Exercise 1: the harbour master ----------


def test_ex1_route_where_she_chose(load):
    exercise = load('ex1_the_harbour_master')
    route = exercise.route_from_harbour_master
    assert route({'next': 'tide_keeper', 'rounds': 1}) == 'tide_keeper'
    assert route({'next': 'berth_clerk', 'rounds': 2}) == 'berth_clerk'
    assert route({'next': 'done', 'rounds': 1}) == END


def test_ex1_route_stops_after_max_rounds(load):
    exercise = load('ex1_the_harbour_master')
    state = {'next': 'tide_keeper', 'rounds': exercise.MAX_ROUNDS}
    assert exercise.route_from_harbour_master(state) == END, 'stop after MAX_ROUNDS rounds'


def test_ex1_the_team_answers(load, fake_model, tool_call):
    exercise = load('ex1_the_harbour_master')
    model = fake_model(
        exercise.Choice(next='tide_keeper'),
        tool_call('tide', day='tomorrow'),
        'High tide tomorrow is at 7.',
        exercise.Choice(next='berth_clerk'),
        tool_call('berth_fee', size='large'),
        'A large berth is 9 gold.',
        exercise.Choice(next='done'),
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.QUESTION)]})
    assert spoken(result) == [
        ('tide_keeper', 'High tide tomorrow is at 7.'),
        ('berth_clerk', 'A large berth is 9 gold.'),
    ], "add each agent as a node, with an edge back to 'harbour_master'"


def test_ex1_a_supervisor_that_never_stops_is_stopped(load, fake_model):
    exercise = load('ex1_the_harbour_master')
    replies = []
    for _ in range(exercise.MAX_ROUNDS):
        replies += [exercise.Choice(next='tide_keeper'), 'The tide is high.']

    model = fake_model(*replies)
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.QUESTION)]})
    assert result['rounds'] == exercise.MAX_ROUNDS
    assert len(spoken(result)) == exercise.MAX_ROUNDS - 1


# ---------- Exercise 2: the newsroom ----------


def test_ex2_the_editor_chooses(load, fake_model, capsys):
    exercise = load('ex2_the_newsroom')
    model = fake_model(exercise.Choice(next='reporter'))
    editor = exercise.make_editor(model)
    update = editor({'messages': [HumanMessage(exercise.REQUEST)], 'rounds': 1})
    assert update['next'] == 'reporter'
    assert update['rounds'] == 2, 'one round higher than before'
    assert [m.text for m in update['messages']] == ['Over to you, reporter.']
    assert update['messages'][0].name == 'editor'
    assert capsys.readouterr().out == '  editor: reporter\n'


def test_ex2_the_editor_sees_the_conversation(load, fake_model):
    exercise = load('ex2_the_newsroom')
    model = fake_model(exercise.Choice(next='done'))
    exercise.make_editor(model)({'messages': [HumanMessage(exercise.REQUEST)]})
    sent = [m.text for m in model.prompts[0]]
    assert sent == [
        exercise.EDITOR_PROMPT,
        exercise.REQUEST,
        'Answered so far: nobody yet. Who writes next?',
    ]


def test_ex2_done_adds_no_message(load, fake_model):
    exercise = load('ex2_the_newsroom')
    update = exercise.make_editor(fake_model(exercise.Choice(next='done')))({'messages': []})
    assert update == {'next': 'done', 'rounds': 1}


def test_ex2_a_bad_reply_ends_the_page(load, fake_model):
    exercise = load('ex2_the_newsroom')
    editor = exercise.make_editor(fake_model('Let me think about that.'))
    update = editor({'messages': [HumanMessage(exercise.REQUEST)]})
    assert update == {'next': 'done', 'rounds': 1}, 'when parsed is None, choose done'


def test_ex2_the_page(load, fake_model, tool_call):
    exercise = load('ex2_the_newsroom')
    model = fake_model(
        exercise.Choice(next='reporter'),
        tool_call('news', town='Millbrook'),
        'The Millbrook bridge is mended.',
        exercise.Choice(next='weather_writer'),
        tool_call('forecast'),
        'Rain, then sun.',
        exercise.Choice(next='done'),
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.REQUEST)]})
    assert spoken(result) == [
        ('reporter', 'The Millbrook bridge is mended.'),
        ('weather_writer', 'Rain, then sun.'),
    ]
