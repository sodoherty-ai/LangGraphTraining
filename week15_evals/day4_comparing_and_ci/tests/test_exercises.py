"""Tests for day 4's exercises.

Most use fake models, so they're free and need no .env. The last one is
an eval: it calls your real model, so it's skipped unless you ask for it.

From this day's folder:

    uv run pytest           # every exercise for today
    uv run pytest -k ex1    # just exercise 1
    uv run pytest --evals   # the exercises, and the herald's eval too
"""

import pytest

from grafholt.llm import get_model

# ---------- Exercise 1: the bake-off ----------


@pytest.fixture
def bake_off(load):
    return load('ex1_the_bake_off')


def test_ex1_make_target(bake_off, fake_model):
    model = fake_model('That comes to 9 copper.')
    target = bake_off.make_target(model, bake_off.SHORT_PROMPT)
    assert callable(target), 'make_target() should return the target function'
    assert target({'order': 'Two loaves and a pie.'}) == {'reply': 'That comes to 9 copper.'}
    system, order = model.prompts[0]
    assert system.text == bake_off.SHORT_PROMPT
    assert order.text == '<order>Two loaves and a pie.</order>'


def test_ex1_targets_keep_their_own_prompt(bake_off, fake_model):
    short_model = fake_model('9 copper.')
    step_model = fake_model('Total: 9 copper')
    bake_off.make_target(short_model, bake_off.SHORT_PROMPT)({'order': 'Two loaves and a pie.'})
    bake_off.make_target(step_model, bake_off.STEP_PROMPT)({'order': 'Two loaves and a pie.'})
    assert short_model.prompts[0][0].text == bake_off.SHORT_PROMPT
    assert step_model.prompts[0][0].text == bake_off.STEP_PROMPT


def result(score: float, seconds: float) -> dict:
    """One result, shaped like evaluate()'s."""
    return {'scores': [{'key': 'right_total', 'score': score, 'comment': ''}], 'seconds': seconds}


def test_ex1_pick_winner(bake_off):
    runs = {
        'short': [result(1, 1.0), result(0, 1.0)],
        'step by step': [result(1, 3.0), result(1, 3.0)],
        'backup': [result(0, 0.5), result(0, 0.5)],
    }
    assert bake_off.pick_winner(runs, 'right_total') == 'step by step'


def test_ex1_a_tie_goes_to_the_faster(bake_off):
    runs = {
        'slow': [result(1, 4.0), result(0, 4.0)],
        'fast': [result(0, 1.0), result(1, 1.0)],
        'slowest': [result(1, 9.0), result(0, 9.0)],
    }
    assert bake_off.pick_winner(runs, 'right_total') == 'fast'


# ---------- Exercise 2: the gate ----------


@pytest.fixture
def gate(load):
    return load('ex2_the_gate')


def test_ex2_failures(gate):
    thresholds = {'gives_the_fact': 0.9, 'no_modern_words': 1.0}
    assert gate.failures({'gives_the_fact': 0.95, 'no_modern_words': 1.0}, thresholds) == []
    assert gate.failures({'gives_the_fact': 0.75, 'no_modern_words': 1.0}, thresholds) == [
        'gives_the_fact: 75%, needs 90%'
    ]


def test_ex2_a_rate_on_the_bar_passes(gate):
    assert gate.failures({'gives_the_fact': 0.9}, {'gives_the_fact': 0.9}) == []


def test_ex2_a_missing_evaluator_fails(gate):
    problems = gate.failures({}, {'no_modern_words': 1.0})
    assert problems == ['no_modern_words: 0%, needs 100%']


def test_ex2_check_the_herald(gate, fake_model):
    replies = ['Hear ye! Market day is Saturday!'] * 3
    replies += ['The bridge reopens Monday!'] * 3
    replies += ['A pie contest, check the website!'] * 3
    replies += ['Alas, I cannot say.'] * 3
    rates = gate.check_the_herald(fake_model(*replies))
    assert rates == {'gives_the_fact': 0.75, 'no_modern_words': 0.75}


def test_ex2_check_the_herald_runs_each_question_three_times(gate, fake_model):
    model = fake_model(*['Saturday, Monday, pie, closed.'] * 12)
    gate.check_the_herald(model)
    assert len(model.prompts) == 12, 'four questions, three times each'


@pytest.mark.evals
def test_ex2_the_herald_meets_the_bar(gate):
    """An eval: the real herald, with your model, must pass the gate."""
    rates = gate.check_the_herald(get_model())
    assert gate.failures(rates, gate.THRESHOLDS) == []
