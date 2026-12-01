"""Shared pytest setup for the whole course.

You don't need to read or change this file.

By default the tests check YOUR code: the files in a day's exercises/
folder, and the grafholt/ package at the top of the repo. Pass
--solutions to run the same tests against the reference answers instead:

    uv run pytest              # your work
    uv run pytest --solutions  # the reference answers

From week 4 it also gives tests a fake_model fixture, so tests never
call a real LLM, and from week 5 a tool_call fixture, for fake replies
that ask for a tool. Week 13 adds fake_model_for, for model calls that
run in parallel.

From week 15, a test marked @pytest.mark.evals is an eval: it calls a
real model, so it's slow and may cost money. Evals are skipped unless
you pass --evals:

    uv run pytest --evals    # the tests, and the evals too
"""

import importlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parent


def pytest_addoption(parser):
    parser.addoption(
        '--solutions',
        action='store_true',
        default=False,
        help='Run the tests against the reference solutions instead of your exercises.',
    )
    parser.addoption(
        '--evals',
        action='store_true',
        default=False,
        help='Also run the evals: tests marked @pytest.mark.evals, which call a real model.',
    )


def pytest_configure(config):
    config.addinivalue_line('markers', 'evals: an eval that calls a real model (needs --evals)')


def pytest_collection_modifyitems(config, items):
    """Skip the evals, unless --evals was given."""
    if config.getoption('--evals'):
        return

    skip = pytest.mark.skip(reason='an eval, which calls a real model: run it with --evals')
    for item in items:
        if item.get_closest_marker('evals'):
            item.add_marker(skip)


@pytest.fixture(scope='session')
def use_solutions(request) -> bool:
    return request.config.getoption('--solutions')


def _day_dir(request) -> Path:
    """The day folder that the running test file belongs to (the parent of tests/)."""
    return Path(request.path).resolve().parent.parent


def _forget_grafholt() -> None:
    """Remove every grafholt module Python has already imported."""
    stale = [loaded for loaded in sys.modules if loaded.split('.')[0] == 'grafholt']
    for loaded in stale:
        del sys.modules[loaded]


@pytest.fixture
def load(request, use_solutions):
    """Load one of this day's exercises by file name, e.g. load('ex1_welcome')."""
    folder = _day_dir(request) / ('solutions' if use_solutions else 'exercises')

    def _load(stem: str):
        # Exercises import the grafholt at the top of the repo. Forget any
        # other copy a capstone test loaded, such as a solutions/ one.
        _forget_grafholt()
        path = folder / f'{stem}.py'
        name = '_course_' + '_'.join(path.relative_to(REPO_ROOT).with_suffix('').parts)
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module

    return _load


@pytest.fixture
def capstone(request, use_solutions):
    """Import a grafholt module: yours, or this day's reference version.

    Usage in a test: character = capstone('grafholt.character')
    """
    root = _day_dir(request) / 'solutions' if use_solutions else REPO_ROOT

    def _import(module_name: str):
        _forget_grafholt()
        sys.path.insert(0, str(root))
        try:
            return importlib.import_module(module_name)
        finally:
            sys.path.remove(str(root))

    return _import


# ---------- Fake chat models (from week 4) ----------
#
# Real models cost money, need a key, and give a different answer each
# time. Tests use a fake instead: it gives the replies you list, in order.
# Week 4, day 4 explains how this works.


class FakeModel(GenericFakeChatModel):
    """A fake chat model with five extras the course needs:

    - it remembers every list of messages it was sent, in .prompts
    - it remembers the names of the tools it was given, in .tool_names
    - it supports with_structured_output(), using fake tool calls
    - it says clearly when it has run out of replies
    - when streamed (week 9), a reply that calls tools keeps its calls
    """

    prompts: list[list[BaseMessage]] = Field(default_factory=list)
    tool_names: list[str] = Field(default_factory=list)

    def bind_tools(self, tools, **kwargs):
        # bind_tools() and with_structured_output() call this. The replies
        # are already written, so it only notes the tools' names.
        self.tool_names = [getattr(tool, 'name', getattr(tool, '__name__', '')) for tool in tools]
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.prompts.append(messages)
        try:
            return super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
        except StopIteration:
            raise AssertionError('The fake model has run out of replies.') from None

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        # Like a real model, the reply comes one word or space at a time.
        # A reply that calls tools comes in one piece, with its calls.
        result = self._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
        message = result.generations[0].message
        if message.tool_calls:
            calls = [
                {
                    'name': call['name'],
                    'args': json.dumps(call['args']),
                    'id': call['id'],
                    'index': index,
                }
                for index, call in enumerate(message.tool_calls)
            ]
            pieces = [AIMessageChunk(content=message.content, tool_call_chunks=calls)]
        else:
            pieces = [AIMessageChunk(content=piece) for piece in re.split(r'(\s)', message.content)]

        pieces[-1].chunk_position = 'last'
        for piece in pieces:
            piece.id = message.id
            if run_manager:
                run_manager.on_llm_new_token(piece.text, chunk=ChatGenerationChunk(message=piece))

            yield ChatGenerationChunk(message=piece)


def as_message(reply) -> AIMessage:
    """Turn one reply into the AIMessage a real model would send back."""
    if isinstance(reply, AIMessage):
        return reply

    if isinstance(reply, BaseModel):
        # Structured output arrives as a tool call named after the class.
        tool_call = {'name': type(reply).__name__, 'args': reply.model_dump(), 'id': 'call_1'}
        return AIMessage(content='', tool_calls=[tool_call])

    return AIMessage(content=reply)


class Replies:
    """Hands out the replies one at a time. An exception is raised instead
    of returned, so a test can make a call fail."""

    def __init__(self, replies: list):
        self.replies = replies

    def __iter__(self):
        return self

    def __next__(self) -> AIMessage:
        if not self.replies:
            raise StopIteration

        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply

        return as_message(reply)


@pytest.fixture
def fake_model():
    """Make a fake model. Each reply can be text, a Pydantic object (for
    structured output) or an AIMessage. An exception is raised when that
    reply's turn comes.

    Usage in a test: model = fake_model('Hello!', 'Goodbye!')
    """

    def _make(*replies) -> FakeModel:
        return FakeModel(messages=Replies(list(replies)))

    return _make


@pytest.fixture
def tool_call():
    """Make a reply that calls a tool, for fake_model() (from week 5).

    Usage in a test:
        model = fake_model(tool_call('roll_dice', sides=6), 'You rolled a 4.')
    """
    counter = iter(range(1, 1000))

    def _make(name: str, **args) -> AIMessage:
        call = {'name': name, 'args': args, 'id': f'call_{next(counter)}'}
        return AIMessage(content='', tool_calls=[call])

    return _make


# ---------- A fake for parallel calls (from week 13) ----------
#
# Calls that run in parallel finish in any order, so a fake that hands
# out replies in turn could give each call the wrong one. This fake picks
# its reply by what it's asked instead.


class MatchingModel(FakeModel):
    """A fake chat model that chooses each reply by the words in the last
    message it's sent: the first key found in that text wins."""

    replies_by_words: dict = Field(default_factory=dict)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.prompts.append(messages)
        text = messages[-1].text
        for words, reply in self.replies_by_words.items():
            if words in text:
                if isinstance(reply, Exception):
                    raise reply

                return ChatResult(generations=[ChatGeneration(message=as_message(reply))])

        raise AssertionError(f'The fake model has no reply for: {text[:80]!r}')


@pytest.fixture
def fake_model_for():
    """Make a fake model that picks its reply by the words it's asked,
    for calls that run in parallel (week 13). Each reply can be anything
    fake_model() takes.

    Usage in a test:
        model = fake_model_for({'Ash': 'A quiet village.', 'Birch': 'A busy town.'})
    """

    def _make(replies_by_words: dict) -> MatchingModel:
        return MatchingModel(messages=iter([]), replies_by_words=replies_by_words)

    return _make
