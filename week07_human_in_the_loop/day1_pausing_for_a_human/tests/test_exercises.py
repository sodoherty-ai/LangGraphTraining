"""Tests for day 1's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.checkpoint.memory import InMemorySaver


def config(thread):
    return {'configurable': {'thread_id': thread}}


# ---------- Exercise 1: the gatekeeper ----------


def test_ex1_ask_name_pauses_with_the_question(load):
    exercise = load('ex1_the_gatekeeper')
    graph = exercise.build_graph(InMemorySaver())
    result = graph.invoke({'visitor': '', 'greeting': ''}, config('ada'))
    assert '__interrupt__' in result, 'call interrupt() in ask_name'
    assert result['__interrupt__'][0].value == 'Who goes there?'
    assert graph.get_state(config('ada')).next == ('ask_name',)


def test_ex1_arrive_returns_the_question(load):
    exercise = load('ex1_the_gatekeeper')
    graph = exercise.build_graph(InMemorySaver())
    assert exercise.arrive(graph, config('ada')) == 'Who goes there?'


def test_ex1_give_name_opens_the_gate(load):
    exercise = load('ex1_the_gatekeeper')
    graph = exercise.build_graph(InMemorySaver())
    exercise.arrive(graph, config('ada'))
    greeting = exercise.give_name(graph, config('ada'), 'Ada')
    assert greeting == 'The gate creaks open. Welcome to Lanternfell, Ada.'
    assert graph.get_state(config('ada')).next == (), 'the run should have finished'


def test_ex1_each_visitor_waits_on_their_own_thread(load):
    exercise = load('ex1_the_gatekeeper')
    graph = exercise.build_graph(InMemorySaver())
    exercise.arrive(graph, config('first'))
    exercise.arrive(graph, config('second'))
    assert exercise.give_name(graph, config('second'), 'Bram').endswith('Bram.')
    assert exercise.give_name(graph, config('first'), 'Ada').endswith('Ada.')


# ---------- Exercise 2: the courier ----------


def test_ex2_waiting_for_reads_the_question(load):
    exercise = load('ex2_the_courier')
    graph = exercise.build_graph(InMemorySaver())
    exercise.deliver(graph, 'mara', 'new boots')
    assert exercise.waiting_for(graph, 'mara') == 'Sign here for your new boots, please.'


def test_ex2_nobody_waiting(load):
    exercise = load('ex2_the_courier')
    graph = exercise.build_graph(InMemorySaver())
    assert exercise.waiting_for(graph, 'bram') is None, 'a thread that never ran'
    exercise.deliver(graph, 'mara', 'new boots')
    graph.invoke(exercise.Command(resume='Mara'), config('mara'))
    assert exercise.waiting_for(graph, 'mara') is None, 'a thread that has finished'


def test_ex2_waiting_for_does_not_run_the_graph(load):
    exercise = load('ex2_the_courier')
    graph = exercise.build_graph(InMemorySaver())
    exercise.deliver(graph, 'mara', 'new boots')
    saves = len(list(graph.get_state_history(config('mara'))))
    exercise.waiting_for(graph, 'mara')
    assert len(list(graph.get_state_history(config('mara')))) == saves, 'use get_state()'


def test_ex2_sign_all_signs_only_the_waiting(load):
    exercise = load('ex2_the_courier')
    graph = exercise.build_graph(InMemorySaver())
    exercise.deliver(graph, 'mara', 'new boots')
    exercise.deliver(graph, 'tam', 'a map')
    signed = exercise.sign_all(graph, ['tam', 'bram', 'mara'], 'the innkeeper')
    assert signed == ['tam', 'mara']
    assert graph.get_state(config('tam')).values['signed_by'] == 'the innkeeper'
    assert exercise.sign_all(graph, ['tam', 'mara'], 'someone else') == [], 'already signed'
    assert graph.get_state(config('mara')).values['signed_by'] == 'the innkeeper'
