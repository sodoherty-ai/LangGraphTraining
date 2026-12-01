"""Tests for day 3's exercises.

No model is needed. Each test makes a run stop part way, with an
error, then checks what happens when it carries on.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest

# ---------- Exercise 1: the caravan ----------


def test_ex1_a_journey_with_no_trouble(load):
    exercise = load('ex1_the_caravan')
    context = exercise.Context(breaks_at='', stages_run=[])
    result = exercise.travel(exercise.build_graph(), 'summer', context)
    assert result['reached'] == ['ford', 'pass', 'inn', 'town']


def test_ex1_carries_on_after_a_break(load):
    exercise = load('ex1_the_caravan')
    graph = exercise.build_graph()
    context = exercise.Context(breaks_at='inn', stages_run=[])
    with pytest.raises(exercise.AxleBroke):
        exercise.travel(graph, 'spring', context)

    result = exercise.travel(graph, 'spring', context)
    assert result['reached'] == ['ford', 'pass', 'inn', 'town']
    assert context.stages_run == ['ford', 'pass', 'inn', 'inn', 'town'], (
        'after the break, carry on with invoke(None, ...): the ford and the pass '
        'should not be travelled again'
    )


def test_ex1_each_thread_is_its_own_journey(load):
    exercise = load('ex1_the_caravan')
    graph = exercise.build_graph()
    context = exercise.Context(breaks_at='pass', stages_run=[])
    with pytest.raises(exercise.AxleBroke):
        exercise.travel(graph, 'spring', context)

    other = exercise.Context(breaks_at='', stages_run=[])
    result = exercise.travel(graph, 'autumn', other)
    assert result['reached'] == ['ford', 'pass', 'inn', 'town']
    assert other.stages_run == ['ford', 'pass', 'inn', 'town']


def test_ex1_saves_every_step(load):
    exercise = load('ex1_the_caravan')
    graph = exercise.build_graph()
    context = exercise.Context(breaks_at='town', stages_run=[])
    with pytest.raises(exercise.AxleBroke):
        exercise.travel(graph, 'winter', context)

    saved = graph.get_state({'configurable': {'thread_id': 'winter'}})
    assert saved.next == ('town',)
    assert saved.values['reached'] == ['ford', 'pass', 'inn']


# ---------- Exercise 2: the paymaster ----------


def payday(exercise, chest, thread_id: str, guards: list[str]) -> None:
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': thread_id}}
    context = exercise.Context(chest)
    try:
        graph.invoke({'guards': guards}, config, context=context)
    except exercise.PurseSnapped:
        graph.invoke(None, config, context=context)


def test_ex2_pays_every_guard(load):
    exercise = load('ex2_the_paymaster')
    chest = exercise.TownChest()
    payday(exercise, chest, 'payday-1', exercise.GUARDS)
    assert chest.book == {
        'payday-1:Brin': 10,
        'payday-1:Wren': 10,
        'payday-1:Oskar': 10,
        'payday-1:Hilde': 10,
    }


def test_ex2_never_pays_twice(load, capsys):
    exercise = load('ex2_the_paymaster')
    chest = exercise.TownChest(snap_after=2)
    payday(exercise, chest, 'payday-1', exercise.GUARDS)
    assert chest.paid_out() == 40, (
        f'{chest.paid_out()} gold paid out, not 40: check each key with has_paid() first'
    )
    printed = capsys.readouterr().out
    assert '  Brin was already paid.' in printed
    assert '  Wren was already paid.' in printed


def test_ex2_a_new_payday_pays_again(load):
    exercise = load('ex2_the_paymaster')
    chest = exercise.TownChest()
    payday(exercise, chest, 'payday-1', ['Brin'])
    payday(exercise, chest, 'payday-2', ['Brin'])
    assert chest.book == {'payday-1:Brin': 10, 'payday-2:Brin': 10}, (
        "build the key from the thread id and the guard, so next week's wages get paid"
    )
