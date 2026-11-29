"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.graph import START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command

# ---------- Exercise 1: the satchel ----------


def pack(exercise, model, satchel):
    start = {'messages': [HumanMessage('Pack my things')], 'satchel': satchel}
    return exercise.build_graph().invoke(start, context=exercise.Context(model=model))


def tool_messages(result):
    return [message.text for message in result['messages'] if message.type == 'tool']


def test_ex1_pick_up(load, fake_model, tool_call):
    exercise = load('ex1_the_satchel')
    model = fake_model(tool_call('pick_up', item='rope'), 'Done.')
    result = pack(exercise, model, ['map'])
    assert result['satchel'] == ['map', 'rope'], 'return a Command that updates the satchel'
    assert tool_messages(result) == ['You put the rope in your satchel.']


def test_ex1_pick_up_when_full(load, fake_model, tool_call):
    exercise = load('ex1_the_satchel')
    model = fake_model(tool_call('pick_up', item='rope'), 'No room.')
    result = pack(exercise, model, ['map', 'bread', 'lantern'])
    assert result['satchel'] == ['map', 'bread', 'lantern'], "a full satchel doesn't change"
    assert tool_messages(result) == [
        'The satchel is full. Drop something before picking up the rope.'
    ]


def test_ex1_drop(load, fake_model, tool_call):
    exercise = load('ex1_the_satchel')
    model = fake_model(tool_call('drop', item='rope'), 'Done.')
    result = pack(exercise, model, ['rope', 'map', 'rope'])
    assert result['satchel'] == ['map', 'rope'], 'drop only one rope'
    assert tool_messages(result) == ['You drop the rope.']


def test_ex1_drop_something_missing(load, fake_model, tool_call):
    exercise = load('ex1_the_satchel')
    model = fake_model(tool_call('drop', item='sword'), 'You had no sword.')
    result = pack(exercise, model, ['map'])
    assert result['satchel'] == ['map']
    assert tool_messages(result) == ["There's no sword in the satchel."]


def test_ex1_a_swap_in_two_steps(load, fake_model, tool_call):
    exercise = load('ex1_the_satchel')
    model = fake_model(
        tool_call('drop', item='rope'), tool_call('pick_up', item='lantern'), 'Swapped.'
    )
    result = pack(exercise, model, ['rope', 'map', 'bread'])
    assert result['satchel'] == ['map', 'bread', 'lantern']
    assert result['messages'][-1].text == 'Swapped.'


def test_ex1_the_state_is_not_changed_in_place(load, fake_model, tool_call):
    exercise = load('ex1_the_satchel')
    satchel = ['map']
    pack(exercise, fake_model(tool_call('pick_up', item='rope'), 'Done.'), satchel)
    assert satchel == ['map'], 'build a new list, instead of changing the one in the state'


# ---------- Exercise 2: test the satchel ----------
#
# Your checks run on the real satchel, and on broken copies of it. A good
# check passes on the real one, and fails on the broken one it's meant to
# catch.


def added(item, runtime):
    message = ToolMessage(f'You put the {item} in your satchel.', tool_call_id=runtime.tool_call_id)
    return Command(update={'satchel': runtime.state['satchel'] + [item], 'messages': [message]})


def forgets_the_update(exercise):
    @tool
    def pick_up(item: str, runtime: ToolRuntime[exercise.Context, exercise.SatchelState]) -> str:
        """Put one item in the satchel."""
        return f'You put the {item} in your satchel.'

    return pick_up


def has_no_limit(exercise):
    @tool
    def pick_up(
        item: str, runtime: ToolRuntime[exercise.Context, exercise.SatchelState]
    ) -> Command:
        """Put one item in the satchel."""
        return added(item, runtime)

    return pick_up


def is_full_but_quiet(exercise):
    @tool
    def pick_up(
        item: str, runtime: ToolRuntime[exercise.Context, exercise.SatchelState]
    ) -> Command | str:
        """Put one item in the satchel."""
        if len(runtime.state['satchel']) >= exercise.SATCHEL_SIZE:
            return 'Done.'

        return added(item, runtime)

    return pick_up


def builder_for(exercise, pick_up):
    """A build_graph() for a copy of the satchel, with this pick_up tool."""

    def build_graph():
        builder = StateGraph(exercise.SatchelState, context_schema=exercise.Context)

        def packer(state, runtime):
            model = runtime.context.model.bind_tools([pick_up])
            return {'messages': [model.invoke(state['messages'])]}

        builder.add_node('packer', packer)
        builder.add_node('tools', ToolNode([pick_up]))
        builder.add_edge(START, 'packer')
        builder.add_conditional_edges('packer', tools_condition)
        builder.add_edge('tools', 'packer')
        return builder.compile()

    return build_graph


@pytest.mark.parametrize(
    'check',
    [
        'check_the_answer_is_the_last_message',
        'check_pick_up_fills_the_satchel',
        'check_a_full_satchel_says_so',
    ],
)
def test_ex2_check_passes_on_the_real_satchel(load, check):
    exercise = load('ex2_test_the_satchel')
    getattr(exercise, check)(exercise.build_graph)


def test_ex2_check_catches_a_tool_that_forgets_the_update(load):
    exercise = load('ex2_test_the_satchel')
    broken = builder_for(exercise, forgets_the_update(exercise))
    with pytest.raises(AssertionError):
        exercise.check_pick_up_fills_the_satchel(broken)


@pytest.mark.parametrize(
    'broken_tool', [has_no_limit, is_full_but_quiet], ids=['no limit', 'quiet']
)
def test_ex2_check_catches_a_bad_full_satchel(load, broken_tool):
    exercise = load('ex2_test_the_satchel')
    broken = builder_for(exercise, broken_tool(exercise))
    with pytest.raises(AssertionError):
        exercise.check_a_full_satchel_says_so(broken)
