"""Tests for day 1's exercises.

These use fake models, or none at all, so they're free and need no .env.
They make the waits between tries much shorter, so they run quickly.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langgraph.pregel import _retry


class NoJitter:
    """Stands in for the random module inside LangGraph's retry code, so
    jitter adds no extra wait, and the tests stay quick."""

    def uniform(self, low: float, high: float) -> float:
        return 0.0


@pytest.fixture(autouse=True)
def quick_retries(monkeypatch):
    monkeypatch.setattr(_retry, 'random', NoJitter())


# ---------- Exercise 1: the ferry ----------


@pytest.fixture
def ferry(load, monkeypatch):
    exercise = load('ex1_the_ferry')
    monkeypatch.setattr(exercise, 'FIRST_WAIT', 0.01)
    return exercise


def test_ex1_should_retry(ferry):
    assert ferry.should_retry(ferry.FogError('fog')) is True
    assert ferry.should_retry(ferry.HighWaterError('high water')) is True
    assert ferry.should_retry(ferry.HoleInHullError('a hole')) is False
    assert ferry.should_retry(KeyError('a bug')) is False


def test_ex1_crosses_after_fog(ferry):
    river = ferry.River([ferry.FogError('fog'), ferry.HighWaterError('high water')])
    result = ferry.build_graph().invoke({'travellers': ['Brin']}, context=ferry.Context(river))
    assert result['crossed'] is True
    assert river.tries == 3, f'expected 3 tries, two failed and one calm, not {river.tries}'


def test_ex1_no_retry_for_a_hole(ferry):
    river = ferry.River([ferry.HoleInHullError('a hole')])
    with pytest.raises(ferry.HoleInHullError):
        ferry.build_graph().invoke({'travellers': ['Brin']}, context=ferry.Context(river))

    assert river.tries == 1, 'a hole in the hull is not worth another try'


def test_ex1_gives_up_after_max_attempts(ferry):
    river = ferry.River([ferry.FogError('fog')] * 10)
    with pytest.raises(ferry.FogError):
        ferry.build_graph().invoke({'travellers': ['Brin']}, context=ferry.Context(river))

    assert river.tries == ferry.MAX_ATTEMPTS, (
        f'expected {ferry.MAX_ATTEMPTS} tries in all, not {river.tries}'
    )


# ---------- Exercise 2: the town crier ----------


@pytest.fixture
def crier(load, monkeypatch):
    exercise = load('ex2_the_town_crier')
    monkeypatch.setattr(exercise, 'FIRST_WAIT', 0.01)
    return exercise


def down() -> ConnectionError:
    return ConnectionError('the provider is down')


def test_ex2_the_crier_answers(crier, fake_model):
    model = fake_model('Hear ye! A fair on Saturday.')
    backup = fake_model()
    result = crier.build_graph().invoke(
        {'news': crier.NEWS}, context=crier.Context(model=model, backup=backup)
    )
    assert result == {
        'news': crier.NEWS,
        'proclamation': 'Hear ye! A fair on Saturday.',
        'cried_by': 'crier',
    }


def test_ex2_retries_then_answers(crier, fake_model):
    model = fake_model(down(), down(), 'Hear ye! At last.')
    result = crier.build_graph().invoke(
        {'news': crier.NEWS}, context=crier.Context(model=model, backup=fake_model())
    )
    assert result['cried_by'] == 'crier', 'retry the main crier before using the backup'
    assert len(model.prompts) == 3


def test_ex2_backup_takes_over(crier, fake_model):
    model = fake_model(down(), down(), down())
    backup = fake_model('Hear ye, from the backup!')
    result = crier.build_graph().invoke(
        {'news': crier.NEWS}, context=crier.Context(model=model, backup=backup)
    )
    assert len(model.prompts) == crier.MAX_ATTEMPTS, 'try the main crier MAX_ATTEMPTS times'
    assert result['cried_by'] == 'backup'
    assert result['proclamation'] == 'Hear ye, from the backup!'
    assert backup.prompts == [crier.crier_messages(crier.NEWS)], (
        "give the backup the same messages: crier_messages(state['news'])"
    )


def test_ex2_plain_notice_when_both_fail(crier, fake_model):
    model = fake_model(down(), down(), down())
    backup = fake_model(down())
    result = crier.build_graph().invoke(
        {'news': crier.NEWS}, context=crier.Context(model=model, backup=backup)
    )
    assert result['cried_by'] == 'notice'
    assert result['proclamation'] == f'NOTICE. {crier.NEWS}'


def test_ex2_says_what_went_wrong(crier, fake_model, capsys):
    model = fake_model(down(), down(), down())
    crier.build_graph().invoke(
        {'news': crier.NEWS},
        context=crier.Context(model=model, backup=fake_model('Hear ye!')),
    )
    printed = capsys.readouterr().out
    assert 'The crier failed (ConnectionError). The backup takes over.' in printed
