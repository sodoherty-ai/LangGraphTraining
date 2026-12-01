"""Tests for day 3's exercises.

These use fake models, or none at all, so they're free and need no .env.
Exercise 2's fake scribe takes a moment over each blurb, and counts how
many scribes were working at once.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import threading
import time

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.types import Command, Send
from pydantic import PrivateAttr

# ---------- Exercise 1: the wedding ----------


def test_ex1_travel(load):
    exercise = load('ex1_the_wedding')
    walks = exercise.travel({'name': 'Brin', 'across_river': False})
    assert walks == Command(goto='feast', update={'arrived': ['Brin']})
    waits = exercise.travel({'name': 'Wren', 'across_river': True})
    assert waits == Command(goto='ferry', update={'at_ferry': ['Wren']})


def test_ex1_everyone_arrives(load):
    exercise = load('ex1_the_wedding')
    result = exercise.build_graph().invoke(
        {'guests': exercise.GUESTS, 'at_ferry': [], 'arrived': [], 'feasts': 0}
    )
    assert sorted(result['arrived']) == [
        'Aunt Hilde',
        'Brin',
        'Cousin Oskar (by ferry)',
        'Wren (by ferry)',
    ]
    assert result['toast'] == 'To the happy couple, from 4 guests!'


def test_ex1_the_feast_starts_once(load):
    exercise = load('ex1_the_wedding')
    result = exercise.build_graph().invoke(
        {'guests': exercise.GUESTS, 'at_ferry': [], 'arrived': [], 'feasts': 0}
    )
    assert result['feasts'] == 1, (
        'the feast started more than once: give it defer=True, so it waits for the ferry'
    )


# ---------- Exercise 2: the scriptorium ----------


class SlowScribe(BaseChatModel):
    """A fake model that takes a moment to answer, and counts the most
    calls it ever had running at once."""

    _running: int = PrivateAttr(default=0)
    _lock: threading.Lock = PrivateAttr(default_factory=threading.Lock)
    peak: int = 0
    calls: int = 0

    @property
    def _llm_type(self) -> str:
        return 'slow-scribe'

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        with self._lock:
            self._running += 1
            self.calls += 1
            self.peak = max(self.peak, self._running)

        time.sleep(0.05)
        with self._lock:
            self._running -= 1

        blurb = f'A fine book called {messages[-1].text}.'
        return ChatResult(generations=[ChatGeneration(message=AIMessage(blurb))])


def test_ex2_the_router(load):
    exercise = load('ex2_the_scriptorium')
    sends = exercise.route_books({'books': ['One Hundred Pies', 'Herbs of the Whispering Wood']})
    assert sends == [
        Send('write_blurb', {'title': 'One Hundred Pies'}),
        Send('write_blurb', {'title': 'Herbs of the Whispering Wood'}),
    ]


def test_ex2_every_book_gets_a_blurb(load):
    exercise = load('ex2_the_scriptorium')
    model = SlowScribe()
    blurbs = exercise.copy_all(exercise.BOOKS, model, 2)
    assert model.calls == 6
    assert blurbs['One Hundred Pies'] == 'A fine book called One Hundred Pies.'
    assert sorted(blurbs) == sorted(exercise.BOOKS)


def test_ex2_only_two_desks(load):
    exercise = load('ex2_the_scriptorium')
    model = SlowScribe()
    exercise.copy_all(exercise.BOOKS, model, 2)
    assert model.peak == 2, (
        f'{model.peak} scribes worked at once: pass {{"max_concurrency": desks}} as the config'
    )


def test_ex2_more_desks(load):
    exercise = load('ex2_the_scriptorium')
    model = SlowScribe()
    exercise.copy_all(exercise.BOOKS, model, 6)
    assert model.peak > 2, 'with six desks, more than two scribes should work at once'
