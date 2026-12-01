"""Tests for day 2's exercises.

These use fake models, or none at all, so they're free and need no .env.
Exercise 2's fake oracle takes as long as each test tells it to, and the
tests make the timeout much shorter, so they run quickly.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import asyncio

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.pregel import _retry

# ---------- Exercise 1: the herbalist ----------


@pytest.fixture
def herbalist(load, monkeypatch):
    exercise = load('ex1_the_herbalist')
    monkeypatch.setattr(exercise, 'READING_SECONDS', 0.0)
    exercise.pages_read.clear()
    return exercise


def test_ex1_the_key(herbalist):
    assert herbalist.herb_key({'customer': 'Brin', 'herb': 'mint'}) == 'mint'
    assert herbalist.herb_key({'customer': 'Oskar', 'herb': ' Sage '}) == 'sage'


def test_ex1_the_key_leaves_out_the_customer(herbalist):
    brin = herbalist.herb_key({'customer': 'Brin', 'herb': 'mint'})
    hilde = herbalist.herb_key({'customer': 'Aunt Hilde', 'herb': 'mint'})
    assert brin == hilde == 'mint', 'who asks makes no difference to what mint is good for'


def test_ex1_answers_every_customer(herbalist):
    graph = herbalist.build_graph()
    result = graph.invoke({'customer': 'Brin', 'herb': 'mint'})
    assert result['reply'] == 'Mint settles the stomach, Brin.'
    result = graph.invoke({'customer': 'Marta', 'herb': 'nightshade'})
    assert result['reply'] == "Sorry, Marta, I don't sell nightshade."


def test_ex1_each_herb_is_read_once(herbalist):
    graph = herbalist.build_graph()
    replies = [
        graph.invoke({'customer': customer, 'herb': herb})['reply']
        for customer, herb in herbalist.CUSTOMERS
    ]
    assert replies[2] == 'Mint settles the stomach, Aunt Hilde.', (
        'the cached look-up is shared, but each customer still gets their own reply'
    )
    assert sorted(herbalist.pages_read) == ['mint', 'nightshade', 'sage'], (
        'each herb should be looked up once: give look_up_herb a cache policy with '
        'key_func=herb_key, and compile with cache=InMemoryCache()'
    )


# ---------- Exercise 2: the oracle ----------


class SlowOracle(BaseChatModel):
    """A fake model that takes the time given for each call, in turn, then answers."""

    delays: list[float]
    calls: int = 0

    @property
    def _llm_type(self) -> str:
        return 'slow-oracle'

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise AssertionError('call the model with await ainvoke(), in an async node')

    async def _agenerate(self, messages, stop=None, run_manager=None, **kwargs):
        delay = self.delays[self.calls]
        self.calls += 1
        await asyncio.sleep(delay)
        return ChatResult(generations=[ChatGeneration(message=AIMessage('The mists say yes.'))])


class NoJitter:
    """Stands in for the random module inside LangGraph's retry code, so
    jitter adds no extra wait."""

    def uniform(self, low: float, high: float) -> float:
        return 0.0


@pytest.fixture
def oracle(load, monkeypatch):
    exercise = load('ex2_the_oracle')
    monkeypatch.setattr(exercise, 'TIMEOUT', 0.2)
    monkeypatch.setattr(exercise, 'FIRST_WAIT', 0.01)
    monkeypatch.setattr(_retry, 'random', NoJitter())
    return exercise


def ask(oracle, model: BaseChatModel) -> dict:
    graph = oracle.build_graph()
    question = {'question': 'Will it rain?'}
    return asyncio.run(graph.ainvoke(question, context=oracle.Context(model=model)))


def test_ex2_the_oracle_answers(oracle, fake_model):
    model = fake_model('Only when the moon is full.')
    assert ask(oracle, model)['answer'] == 'Only when the moon is full.'
    assert model.prompts == [oracle.oracle_messages('Will it rain?')]


def test_ex2_too_slow_then_quick(oracle):
    model = SlowOracle(delays=[5, 0.01])
    assert ask(oracle, model)['answer'] == 'The mists say yes.'
    assert model.calls == 2, 'the first try should time out after TIMEOUT seconds, then retry'


def test_ex2_too_slow_twice(oracle):
    model = SlowOracle(delays=[5, 5])
    assert ask(oracle, model)['answer'] == oracle.SILENT, 'use oracle_silent as the error handler'
    assert model.calls == oracle.MAX_ATTEMPTS
