"""Tests for day 2's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END

# ---------- Exercise 1: the alchemist ----------


def brew_for(exercise, model, question='Make me something'):
    graph = exercise.build_graph()
    return graph.invoke({'messages': [HumanMessage(question)]}, context=exercise.Context(model))


def test_ex1_router_goes_to_tools(load, tool_call):
    exercise = load('ex1_the_alchemist')
    state = {'messages': [HumanMessage('Hi'), tool_call('list_ingredients')]}
    assert exercise.route_after_alchemist(state) == 'tools'


def test_ex1_router_ends_on_an_answer(load):
    exercise = load('ex1_the_alchemist')
    state = {'messages': [HumanMessage('Hi'), AIMessage('Here you are.')]}
    assert exercise.route_after_alchemist(state) == END


def test_ex1_alchemist_sends_the_prompt_and_the_tools(load, fake_model):
    exercise = load('ex1_the_alchemist')
    model = fake_model('Good day.')
    result = brew_for(exercise, model, 'Hello Esk')
    assert model.tool_names == ['list_ingredients', 'brew'], 'bind TOOLS to the model'
    prompt = model.prompts[0]
    assert isinstance(prompt[0], SystemMessage) and prompt[0].text == exercise.ALCHEMIST_PROMPT
    assert prompt[1].text == 'Hello Esk'
    assert [message.text for message in result['messages']] == ['Hello Esk', 'Good day.'], (
        "return only the reply, and don't save the system prompt in the state"
    )


def test_ex1_loops_until_the_model_answers(load, fake_model, tool_call):
    exercise = load('ex1_the_alchemist')
    model = fake_model(
        tool_call('list_ingredients'),
        tool_call('brew', first='moonmoss', second='frog spit'),
        'I made you a potion of night sight.',
    )
    result = brew_for(exercise, model)
    assert len(model.prompts) == 3, 'after the tools, go back to the alchemist'
    tool_results = [message.text for message in result['messages'] if message.type == 'tool']
    assert tool_results[1] == 'moonmoss and frog spit make a potion of night sight.'
    assert result['messages'][-1].text == 'I made you a potion of night sight.'
    assert isinstance(model.prompts[2][-1], ToolMessage), 'the model sees the tool results'


def test_ex1_graph_declares_its_context(load):
    exercise = load('ex1_the_alchemist')
    assert exercise.build_graph().builder.context_schema is exercise.Context


# ---------- Exercise 2: the night watch ----------


def test_ex2_checks_the_gates(load, fake_model, tool_call):
    exercise = load('ex2_the_night_watch')
    model = fake_model(
        tool_call('check_gate', gate='north'),
        tool_call('check_gate', gate='river'),
        'The north gate is locked, but the river gate is open!',
    )
    answer = exercise.ask(model, 'Are the gates secure?')
    assert answer == 'The north gate is locked, but the river gate is open!'
    assert model.prompts[2][-1].text == 'The river gate is left open.'


def test_ex2_uses_tools_condition(load):
    exercise = load('ex2_the_night_watch')
    graph = exercise.build_graph()
    branches = graph.builder.branches.get('watchman', {})
    assert 'tools_condition' in branches, 'use tools_condition as the router after watchman'


def test_ex2_gives_up_when_the_loop_never_ends(load, fake_model, tool_call):
    exercise = load('ex2_the_night_watch')
    replies = [tool_call('check_gate', gate='north') for _ in range(20)]
    model = fake_model(*replies)
    assert exercise.ask(model, 'Check the north gate') == exercise.GIVE_UP
    assert len(model.prompts) <= exercise.RECURSION_LIMIT, 'set the recursion limit in the config'
