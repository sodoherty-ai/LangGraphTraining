"""Tests for day 3's exercises.

These use fake models, so they're free and need no .env. One fake plays
every agent: they take its replies in turn.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

READER = {'configurable': {'thread_id': 'reader-1'}}


def say(graph, words, config=READER):
    return graph.invoke({'messages': [HumanMessage(words)]}, config)


# ---------- Exercise 1: the library ----------


def test_ex1_route_to_active(load):
    exercise = load('ex1_the_library')
    assert exercise.route_to_active({'messages': []}) == 'librarian', 'a new reader has no active'
    assert exercise.route_to_active({'messages': [], 'active': 'archivist'}) == 'archivist'


def test_ex1_a_handoff_makes_the_archivist_active(load, fake_model, tool_call):
    exercise = load('ex1_the_library')
    model = fake_model(tool_call('transfer_to_archivist'), 'Yes, an old map of the Crypt.')
    result = say(exercise.build_graph(model), exercise.READER_SAYS[1])
    assert result['active'] == 'archivist', "add 'active': agent_name to the update"
    assert [m.type for m in result['messages']] == ['human', 'ai', 'tool', 'ai']
    assert result['messages'][-1].name == 'archivist'


def test_ex1_the_next_turn_starts_with_the_archivist(load, fake_model, tool_call):
    exercise = load('ex1_the_library')
    model = fake_model(
        tool_call('transfer_to_archivist'),
        'Yes, an old map of the Crypt.',
        'East of the Whispering Wood.',
    )
    graph = exercise.build_graph(model)
    say(graph, exercise.READER_SAYS[1])
    result = say(graph, exercise.READER_SAYS[2])
    assert result['messages'][-1].name == 'archivist', (
        'route_to_active() starts with the active agent'
    )
    assert result['messages'][-1].text == 'East of the Whispering Wood.'


def test_ex1_handoffs_are_capped(load, fake_model, tool_call):
    exercise = load('ex1_the_library')
    model = fake_model(
        tool_call('transfer_to_archivist'),
        tool_call('transfer_to_librarian'),
        tool_call('transfer_to_archivist'),
        'Very well.',
    )
    result = say(exercise.build_graph(model), exercise.READER_SAYS[0])
    assert result['messages'][-2].text == 'No more handing on. Answer the reader yourself.'
    assert result['active'] == 'librarian'


# ---------- Exercise 2: the watch house ----------


def test_ex2_talk(load, fake_model, tool_call):
    exercise = load('ex2_the_watch_house')
    model = fake_model(tool_call('report', trouble='wolves'), 'A patrol will go out.')
    graph = exercise.build_graph(model, InMemorySaver())
    assert (
        exercise.talk(graph, 'ada', exercise.VISITOR_SAYS[0]) == 'sergeant: A patrol will go out.'
    )


def test_ex2_the_captain_stays_active(load, fake_model, tool_call):
    exercise = load('ex2_the_watch_house')
    model = fake_model(
        'A patrol will go out.',
        tool_call('transfer_to_captain'),
        'Ten gold for wolves.',
        'Bring proof to the watch house.',
    )
    graph = exercise.build_graph(model, InMemorySaver())
    replies = [exercise.talk(graph, 'ada', words) for words in exercise.VISITOR_SAYS]
    assert replies == [
        'sergeant: A patrol will go out.',
        'captain: Ten gold for wolves.',
        'captain: Bring proof to the watch house.',
    ], 'start at route_to_active, and compile with the checkpointer'


def test_ex2_only_the_new_words_go_in(load, fake_model):
    exercise = load('ex2_the_watch_house')
    model = fake_model('First.', 'Second.')
    graph = exercise.build_graph(model, InMemorySaver())
    exercise.talk(graph, 'ada', 'One')
    exercise.talk(graph, 'ada', 'Two')
    second_prompt = [m.text for m in model.prompts[1]]
    assert second_prompt == [exercise.SERGEANT_PROMPT, 'One', 'First.', 'Two'], (
        'the conversation comes from the save, so send only the new words'
    )


def test_ex2_each_visitor_is_a_thread(load, fake_model):
    exercise = load('ex2_the_watch_house')
    model = fake_model('Hello, Ada.', 'Hello, Bram.')
    graph = exercise.build_graph(model, InMemorySaver())
    exercise.talk(graph, 'ada', 'Hi')
    exercise.talk(graph, 'bram', 'Hi')
    assert [m.text for m in model.prompts[1]] == [exercise.SERGEANT_PROMPT, 'Hi']
