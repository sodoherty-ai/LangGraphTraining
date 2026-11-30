"""Tests for day 3's exercises.

No models today, so these are free and give the same results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

# ---------- Exercise 1: the ferry ----------


def start_journey(exercise, late=False):
    graph = exercise.build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'test'}}
    result = graph.invoke({'coins': 6, 'late': late}, config)
    return graph, config, result


def test_ex1_the_question_pauses_the_journey(load):
    exercise = load('ex1_the_ferry')
    result = start_journey(exercise)[2]
    assert '__interrupt__' in result, 'ask_fare should pause with interrupt()'
    assert result['__interrupt__'][0].value == 'The ferryman wants 2 coins. Pay? (yes/no)'


def test_ex1_paying_crosses(load):
    exercise = load('ex1_the_ferry')
    graph, config = start_journey(exercise)[:2]
    result = graph.invoke(Command(resume='  Yes '), config)
    assert result['paid'] is True
    assert result['coins'] == 4


def test_ex1_refusing_stays(load):
    exercise = load('ex1_the_ferry')
    graph, config = start_journey(exercise)[:2]
    result = graph.invoke(Command(resume='no'), config)
    assert result['paid'] is False
    assert result['coins'] == 6


def test_ex1_waiting_fare(load):
    exercise = load('ex1_the_ferry')
    graph, config = start_journey(exercise, late=True)[:2]
    assert exercise.waiting_fare(graph, config) == exercise.LATE_FARE, (
        'use get_state(config, subgraphs=True), and read the fare from .tasks[0].state'
    )
    graph.invoke(Command(resume='yes'), config)
    assert exercise.waiting_fare(graph, config) is None, 'nothing is paused after the answer'


# ---------- Exercise 2: the parrot ----------


def teach(graph, customer, word):
    return graph.invoke({'word': word}, {'configurable': {'thread_id': customer}})['reply']


def test_ex2_one_word(load):
    exercise = load('ex2_the_parrot')
    graph = exercise.build_graph(InMemorySaver())
    assert teach(graph, 'ada', 'hello') == 'HELLO!'


def test_ex2_the_parrot_remembers(load):
    exercise = load('ex2_the_parrot')
    graph = exercise.build_graph(InMemorySaver())
    teach(graph, 'ada', 'hello')
    teach(graph, 'ada', 'fish')
    assert teach(graph, 'ada', 'boat') == 'HELLO! FISH! BOAT!', (
        'compile the parrot with checkpointer=True, so it remembers between visits'
    )


def test_ex2_each_customer_has_their_own_words(load):
    exercise = load('ex2_the_parrot')
    graph = exercise.build_graph(InMemorySaver())
    teach(graph, 'ada', 'hello')
    assert teach(graph, 'bram', 'rope') == 'ROPE!', 'each customer is a thread of their own'
