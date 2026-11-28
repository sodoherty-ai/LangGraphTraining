"""Tests for day 1's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.checkpoint.memory import InMemorySaver

# ---------- Exercise 1: the quest board ----------


def test_ex1_compiles_with_the_checkpointer(load):
    exercise = load('ex1_the_quest_board')
    checkpointer = InMemorySaver()
    graph = exercise.build_graph(checkpointer)
    assert graph.checkpointer is checkpointer, 'pass the checkpointer to compile()'
    assert 'pin_quest' in graph.nodes


def test_ex1_remembers_earlier_quests(load):
    exercise = load('ex1_the_quest_board')
    graph = exercise.build_graph(InMemorySaver())
    exercise.take_quest(graph, 'tam', 'Find the lost cat')
    quests = exercise.take_quest(graph, 'tam', 'Clear the cellar')
    assert quests == ['Find the lost cat', 'Clear the cellar']


def test_ex1_each_adventurer_has_their_own_thread(load):
    exercise = load('ex1_the_quest_board')
    graph = exercise.build_graph(InMemorySaver())
    exercise.take_quest(graph, 'tam', 'Find the lost cat')
    assert exercise.take_quest(graph, 'mara', 'Guard the bridge') == ['Guard the bridge']
    saved = graph.get_state({'configurable': {'thread_id': 'tam'}}).values
    assert saved['quests'] == ['Find the lost cat'], "use the adventurer's name as the thread_id"


# ---------- Exercise 2: the innkeeper's memory ----------


def test_ex2_guest_config_uses_the_name(load):
    exercise = load('ex2_the_innkeepers_memory')
    assert exercise.guest_config('tam') == {'configurable': {'thread_id': 'tam'}}


def test_ex2_reads_the_nights_stayed(load):
    exercise = load('ex2_the_innkeepers_memory')
    graph = exercise.build_graph()
    graph.invoke({'nights': 2}, {'configurable': {'thread_id': 'tam'}})
    graph.invoke({'nights': 3}, {'configurable': {'thread_id': 'tam'}})
    assert exercise.nights_stayed(graph, 'tam') == 5


def test_ex2_a_new_guest_has_stayed_no_nights(load):
    exercise = load('ex2_the_innkeepers_memory')
    assert exercise.nights_stayed(exercise.build_graph(), 'bram') == 0


def test_ex2_reading_books_nothing(load):
    exercise = load('ex2_the_innkeepers_memory')
    graph = exercise.build_graph()
    graph.invoke({'nights': 1}, {'configurable': {'thread_id': 'tam'}})
    exercise.nights_stayed(graph, 'tam')
    exercise.nights_stayed(graph, 'tam')
    history = list(graph.get_state_history({'configurable': {'thread_id': 'tam'}}))
    assert len(history) == 3, 'read with get_state(), not invoke()'
    assert exercise.nights_stayed(graph, 'tam') == 1
