"""Tests for day 3's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


def config(thread):
    return {'configurable': {'thread_id': thread}}


def question(result):
    return result['__interrupt__'][0].value


# ---------- Exercise 1: the ferryman ----------


def test_ex1_asks_for_the_fare(load):
    exercise = load('ex1_the_ferryman')
    graph = exercise.build_graph(InMemorySaver())
    result = graph.invoke({'paid': 0}, config('ada'))
    assert '__interrupt__' in result, 'call interrupt() in ask_fare'
    assert question(result) == exercise.ASK


def test_ex1_a_good_fare_is_paid(load):
    exercise = load('ex1_the_ferryman')
    graph = exercise.build_graph(InMemorySaver())
    graph.invoke({'paid': 0}, config('ada'))
    result = graph.invoke(Command(resume='5'), config('ada'))
    assert result['paid'] == 5, 'return the fare as an int'


def test_ex1_keeps_asking_until_it_makes_sense(load):
    exercise = load('ex1_the_ferryman')
    graph = exercise.build_graph(InMemorySaver())
    graph.invoke({'paid': 0}, config('ada'))
    result = graph.invoke(Command(resume='lots'), config('ada'))
    assert question(result) == exercise.NOT_A_NUMBER
    result = graph.invoke(Command(resume='2'), config('ada'))
    assert question(result) == exercise.TOO_FEW
    result = graph.invoke(Command(resume='3'), config('ada'))
    assert '__interrupt__' not in result
    assert result['paid'] == 3


def test_ex1_gives_up_after_max_attempts(load):
    exercise = load('ex1_the_ferryman')
    graph = exercise.build_graph(InMemorySaver())
    result = graph.invoke({'paid': 0}, config('bo'))
    for answer in ['lots', '1', 'two']:
        result = graph.invoke(Command(resume=answer), config('bo'))

    assert '__interrupt__' not in result, f'stop asking after {exercise.MAX_ATTEMPTS} answers'
    assert result['paid'] == 0, 'give up with 0 when no answer was good'


# ---------- Exercise 2: fix the merchant ----------


def sell(exercise, customer, answer):
    graph = exercise.build_graph(InMemorySaver())
    graph.invoke({'customer': customer, 'outcome': ''}, config(customer))
    return graph.invoke(Command(resume=answer), config(customer))


def test_ex2_confirm_asks_first(load):
    exercise = load('ex2_fix_the_merchant')
    exercise.MONEY_BOX.clear()
    graph = exercise.build_graph(InMemorySaver())
    result = graph.invoke({'customer': 'Ada', 'outcome': ''}, config('ada'))
    assert '__interrupt__' in result, 'call interrupt() in confirm'
    assert question(result) == 'A fine sword, 30 gold. Will you buy it?'
    assert exercise.MONEY_BOX == [], 'take no payment before the answer'


def test_ex2_yes_pays_once(load):
    exercise = load('ex2_fix_the_merchant')
    exercise.MONEY_BOX.clear()
    result = sell(exercise, 'Ada', 'yes')
    assert result['outcome'] == 'Ada buys the sword.'
    assert exercise.MONEY_BOX == [30], 'the payment should be taken exactly once'


def test_ex2_no_pays_nothing(load):
    exercise = load('ex2_fix_the_merchant')
    exercise.MONEY_BOX.clear()
    result = sell(exercise, 'Bram', 'no')
    assert result['outcome'] == 'Bram walks away.'
    assert exercise.MONEY_BOX == []
