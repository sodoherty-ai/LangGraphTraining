"""Tests for day 2's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

# ---------- Exercise 1: name the quest ----------

QUEST = {'hero': 'Mara the rogue', 'quest': 'find the lost bell'}


def test_ex1_title_comes_from_the_model(load, fake_model):
    exercise = load('ex1_name_the_quest')
    context = exercise.Context(model=fake_model('The Bell of Ashford'))
    result = exercise.build_graph().invoke(QUEST, context=context)
    assert result['title'] == 'The Bell of Ashford'


def test_ex1_title_is_trimmed(load, fake_model):
    exercise = load('ex1_name_the_quest')
    context = exercise.Context(model=fake_model('  "The Bell of Ashford"\n'))
    result = exercise.build_graph().invoke(QUEST, context=context)
    assert result['title'] == 'The Bell of Ashford', 'trim spaces, new lines and quote marks'


def test_ex1_prompt_is_filled_in(load, fake_model):
    exercise = load('ex1_name_the_quest')
    model = fake_model('A Title')
    exercise.build_graph().invoke(QUEST, context=exercise.Context(model=model))
    assert len(model.prompts) == 1, 'name_quest() should call the model once'
    prompt = model.prompts[0][-1].text
    expected = exercise.TITLE_PROMPT.format(hero='Mara the rogue', quest='find the lost bell')
    assert prompt == expected, 'send TITLE_PROMPT with the hero and quest filled in'


def test_ex1_graph_declares_its_context(load):
    exercise = load('ex1_name_the_quest')
    graph = exercise.build_graph()
    assert graph.builder.context_schema is exercise.Context, 'add context_schema=Context'


# ---------- Exercise 2: the oracle ----------


def ask(exercise, model, messages):
    graph = exercise.build_graph()
    return graph.invoke({'messages': messages}, context=exercise.Context(model=model))


def test_ex2_reply_is_added(load, fake_model):
    exercise = load('ex2_the_oracle')
    result = ask(exercise, fake_model('The mist knows.'), [HumanMessage('Will I find gold?')])
    messages = result['messages']
    assert len(messages) == 2, 'the state should hold the question and the reply'
    assert isinstance(messages[1], AIMessage)
    assert messages[1].text == 'The mist knows.'


def test_ex2_system_prompt_is_sent_first(load, fake_model):
    exercise = load('ex2_the_oracle')
    model = fake_model('The mist knows.')
    ask(exercise, model, [HumanMessage('Will I find gold?')])
    assert len(model.prompts) == 1, 'oracle() should call the model once'
    sent = model.prompts[0]
    assert isinstance(sent[0], SystemMessage), 'put the SystemMessage first'
    assert sent[0].content == exercise.ORACLE_PROMPT
    assert sent[1].text == 'Will I find gold?'


def test_ex2_system_prompt_is_not_saved(load, fake_model):
    exercise = load('ex2_the_oracle')
    result = ask(exercise, fake_model('The mist knows.'), [HumanMessage('Will I find gold?')])
    assert not any(isinstance(message, SystemMessage) for message in result['messages']), (
        "the system prompt is only for the call. Don't return it."
    )


def test_ex2_sends_the_history(load, fake_model):
    exercise = load('ex2_the_oracle')
    model = fake_model('Yes, in the north.')
    history = [
        HumanMessage('Will I find gold?'),
        AIMessage('The mist knows.'),
        HumanMessage('Where?'),
    ]
    result = ask(exercise, model, history)
    assert [message.text for message in model.prompts[0][1:]] == [
        'Will I find gold?',
        'The mist knows.',
        'Where?',
    ]
    assert len(result['messages']) == 4
