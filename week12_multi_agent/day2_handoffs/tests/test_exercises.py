"""Tests for day 2's exercises.

These use fake models, so they're free and need no .env. One fake plays
every agent: they take its replies in turn.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import HumanMessage


def steps(result) -> list[str]:
    """What happened after the first message, one short line per message."""
    lines = []
    for message in result['messages'][1:]:
        if message.type == 'tool':
            lines.append(f'tool: {message.text}')
        elif message.tool_calls:
            lines.append(f'{message.name} calls {message.tool_calls[0]["name"]}')
        else:
            lines.append(f'{message.name}: {message.text}')

    return lines


# ---------- Exercise 1: the stables ----------


def test_ex1_the_handoff_tool(load):
    exercise = load('ex1_the_stables')
    handoff = exercise.make_handoff('farrier')
    assert handoff.name == 'transfer_to_farrier'
    assert handoff.description == 'Pass the traveller to the farrier.'
    assert handoff.args == {}, 'the only argument is runtime, which the model never sees'


def test_ex1_a_handoff(load, fake_model, tool_call):
    exercise = load('ex1_the_stables')
    model = fake_model(
        tool_call('transfer_to_farrier'),
        tool_call('shoe_price'),
        'A set of shoes is 6 gold.',
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.TRAVELLER)]})
    assert steps(result) == [
        'stablehand calls transfer_to_farrier',
        'tool: Passed to the farrier. You are the farrier now: answer the traveller yourself, with your own tools.',
        'farrier calls shoe_price',
        'tool: A set of shoes: 6 gold.',
        'farrier: A set of shoes is 6 gold.',
    ], "include the agent's own tool call in the update, then the ToolMessage"


def test_ex1_the_next_agent_sees_the_handoff(load, fake_model, tool_call):
    exercise = load('ex1_the_stables')
    model = fake_model(tool_call('transfer_to_farrier'), 'Six gold.')
    exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.TRAVELLER)]})
    farrier_saw = model.prompts[1]
    assert [m.type for m in farrier_saw] == ['system', 'human', 'ai', 'tool']
    assert farrier_saw[-1].name == 'transfer_to_farrier', 'name the ToolMessage after the tool'


def test_ex1_handoffs_are_capped(load, fake_model, tool_call):
    exercise = load('ex1_the_stables')
    model = fake_model(
        tool_call('transfer_to_farrier'),
        tool_call('transfer_to_stablehand'),
        tool_call('transfer_to_farrier'),
        'Fine, I will help you myself.',
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.TRAVELLER)]})
    assert steps(result)[-2:] == [
        'tool: No more handing on. Answer the traveller yourself.',
        'stablehand: Fine, I will help you myself.',
    ], 'after MAX_HANDOFFS, return the string instead of a Command'


# ---------- Exercise 2: the apothecary ----------


def test_ex2_no_handoff_needed(load, fake_model, tool_call):
    exercise = load('ex2_the_apothecary')
    model = fake_model(tool_call('herb_price', herb='sage'), 'Sage is 1 gold.')
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage('How much is sage?')]})
    assert steps(result) == [
        'herbalist calls herb_price',
        'tool: sage: 1 gold a bunch.',
        'herbalist: Sage is 1 gold.',
    ], 'start at the herbalist, and end when an agent answers'


def test_ex2_a_handoff_to_the_healer(load, fake_model, tool_call):
    exercise = load('ex2_the_apothecary')
    model = fake_model(
        tool_call('transfer_to_healer'),
        tool_call('treat', wound='wolf bite'),
        'There. Rest for a day.',
    )
    result = exercise.build_graph(model).invoke({'messages': [HumanMessage(exercise.CUSTOMER)]})
    assert steps(result)[-1] == 'healer: There. Rest for a day.'


def test_ex2_destinations(load, fake_model):
    exercise = load('ex2_the_apothecary')
    nodes = exercise.build_graph(fake_model()).builder.nodes
    assert nodes['herbalist'].ends == ('healer',), (
        "add_node('herbalist', ..., destinations=('healer',))"
    )
    assert nodes['healer'].ends == ('herbalist',)
