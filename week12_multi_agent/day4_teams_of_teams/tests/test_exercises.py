"""Tests for day 4's exercises.

These use fake models, so they're free and need no .env. One fake plays
every part: the supervisors and the agents take its replies in turn.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def said(result) -> list[tuple[str, str]]:
    """Everything the supervisor saw after the request, as (name, text)."""
    return [(m.name, m.text) for m in result['messages'][1:]]


# ---------- Exercise 1: the expedition ----------


def test_ex1_report_leaves_out_the_working(load):
    exercise = load('ex1_the_expedition')
    call = {'name': 'scout', 'args': {'destination': 'the Watchtower'}, 'id': 'c1'}
    messages = [
        HumanMessage('Check the road.'),
        AIMessage('', tool_calls=[call]),
        ToolMessage('The road is clear.', tool_call_id='c1'),
        AIMessage('The road is clear.'),
        AIMessage('Mind the bridge.'),
    ]
    assert exercise.report(messages) == 'The road is clear. Mind the bridge.'


def test_ex1_the_team_gets_only_the_brief(load, fake_model):
    exercise = load('ex1_the_expedition')
    model = fake_model('The road is clear.')
    team_node = exercise.make_team_node(exercise.create_agent(model, []), 'scouts')
    state = {'messages': [HumanMessage(exercise.REQUEST)], 'task': 'Check the road.'}
    update = team_node(state)
    assert [m.text for m in model.prompts[0]] == ['Check the road.'], (
        "invoke the team with only state['task'], not the whole conversation"
    )
    assert len(update['messages']) == 1
    assert update['messages'][0].type == 'ai'
    assert update['messages'][0].name == 'scouts', 'name the report after the team'
    assert update['messages'][0].text == 'The road is clear.'


def test_ex1_the_leader_sees_only_reports(load, fake_model, tool_call):
    exercise = load('ex1_the_expedition')
    model = fake_model(
        exercise.Choice(next='scouts', task='Check the road to the Watchtower.'),
        tool_call('scout', destination='the Watchtower'),
        'The road is clear.',
        exercise.Choice(next='porters', task='Pack for three days.'),
        tool_call('pack', days=3),
        'Nine meals each.',
        exercise.Choice(next='done', task=''),
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.REQUEST)]})
    assert said(result) == [('scouts', 'The road is clear.'), ('porters', 'Nine meals each.')]


# ---------- Exercise 2: the summer fair ----------


def test_ex2_a_team_of_teams(load, fake_model, tool_call):
    exercise = load('ex2_the_fair')
    model = fake_model(
        exercise.Choice(next='games', task='Set up two contests.'),
        exercise.GamesChoice(next='archery'),
        tool_call('set_targets', lanes=4),
        'Four targets are up.',
        exercise.GamesChoice(next='tug_of_war'),
        tool_call('set_rope'),
        'The rope is out.',
        exercise.GamesChoice(next='done'),
        exercise.Choice(next='food', task='Food for a hundred.'),
        tool_call('order_food', people=100),
        'A hundred pies are ordered.',
        exercise.Choice(next='done', task=''),
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.REQUEST)]})
    assert said(result) == [
        ('games', 'Four targets are up. The rope is out.'),
        ('food', 'A hundred pies are ordered.'),
    ], "the organiser sees one report from each team, and none of the games team's working"


def test_ex2_the_nodes(load, fake_model):
    exercise = load('ex2_the_fair')
    nodes = set(exercise.build_graph(fake_model()).get_graph().nodes)
    assert {'organiser', 'games', 'food'} <= nodes
