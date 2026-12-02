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
run in parallel. Week 16 adds fake_client, a stand-in for the LangGraph
server and its client, so tests never need a server running. The expert
challenges add challenge, which imports your build of a challenge, and
scripted_model, a fake that answers each request by the schema it asks for.

From week 15, a test marked @pytest.mark.evals is an eval: it calls a
real model, so it's slow and may cost money. Evals are skipped unless
you pass --evals:

    uv run pytest --evals    # the tests, and the evals too
"""

import dataclasses
import importlib
import importlib.util
import json
import re
import sys
import time
import uuid
from collections.abc import Callable
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command, Interrupt
from langgraph_sdk.schema import StreamPart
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


# ---------- A fake LangGraph server (from week 16) ----------
#
# The real server runs in another program, and the SDK's client talks to
# it over HTTP. The fake runs your graphs right here instead, with the
# same methods and the same shapes of reply, so a test can hand it to
# your code in place of the real client. Only what the course uses is
# here. One extra: crons.fire() runs a cron at once, like the server
# would when its time comes.


def _as_json(value):
    """Send a value through JSON and back, as the real server does."""

    def plain(thing):
        if isinstance(thing, Interrupt):
            return {'value': thing.value, 'id': thing.id}

        if isinstance(thing, BaseModel):
            return thing.model_dump()

        if dataclasses.is_dataclass(thing):
            return dataclasses.asdict(thing)

        raise TypeError(f'The server cannot send a {type(thing).__name__} as JSON.')

    return json.loads(json.dumps(value, default=plain))


def _matches(metadata: dict, wanted: dict | None) -> bool:
    return all(metadata.get(key) == value for key, value in (wanted or {}).items())


class FakeServer:
    """What the server holds: graphs, assistants, threads, runs, crons and a store."""

    def __init__(self, graphs: dict, user: str | None):
        self.user = user  # the player the server's auth would say is asking
        self.checkpointer = InMemorySaver()
        self.memory = InMemoryStore()
        self.graphs = {
            graph_id: graph.copy(update={'checkpointer': self.checkpointer, 'store': self.memory})
            for graph_id, graph in graphs.items()
        }
        self.assistants = {}
        for graph_id in graphs:
            assistant_id = str(uuid.uuid5(uuid.NAMESPACE_URL, graph_id))
            self.assistants[assistant_id] = {
                'assistant_id': assistant_id,
                'graph_id': graph_id,
                'name': graph_id,
                'context': {},
                'metadata': {},
            }

        self.threads = {}
        self.runs = {}
        self.crons = {}

    def assistant(self, assistant_id: str) -> dict:
        """An assistant by its id, or the default one for a graph by the graph's name."""
        for assistant in self.assistants.values():
            if assistant_id == assistant['assistant_id']:
                return assistant

        for assistant in self.assistants.values():
            if assistant_id == assistant['graph_id'] == assistant['name']:
                return assistant

        raise AssertionError(f'The fake server has no assistant or graph called {assistant_id!r}.')

    def thread(self, thread_id: str) -> dict:
        if thread_id not in self.threads:
            raise AssertionError(f'The fake server has no thread {thread_id!r}.')

        return self.threads[thread_id]

    def run_graph(self, thread_id, assistant_id, input, command, context, stream_mode):
        """Run a graph on a thread, yielding what graph.stream() yields."""
        assistant = self.assistant(assistant_id)
        graph = self.graphs[assistant['graph_id']]
        if thread_id is None:
            thread_id = self.new_thread({})['thread_id']

        settings = {**assistant['context'], **(context or {})}
        schema = graph.builder.context_schema
        if schema is not None and dataclasses.is_dataclass(schema):
            settings = schema(**settings)

        graph_input = Command(**command) if command else input
        config = {'configurable': {'thread_id': thread_id}}
        if self.user:
            config['configurable']['langgraph_auth_user_id'] = self.user

        yield from graph.stream(graph_input, config, context=settings, stream_mode=stream_mode)

    def result(self, thread_id: str) -> dict:
        """The thread's values, plus __interrupt__ when it's waiting for an answer."""
        graph_id = self.threads[thread_id]['graph_id']
        snapshot = self.graphs[graph_id].get_state({'configurable': {'thread_id': thread_id}})
        values = dict(snapshot.values)
        if snapshot.interrupts:
            values['__interrupt__'] = list(snapshot.interrupts)

        return _as_json(values)

    def new_thread(self, metadata: dict | None) -> dict:
        thread_id = str(uuid.uuid4())
        self.threads[thread_id] = {
            'thread_id': thread_id,
            'metadata': dict(metadata or {}),
            'status': 'idle',
            'graph_id': None,
        }
        return self.threads[thread_id]


class FakeAssistants:
    def __init__(self, server: FakeServer, client):
        self.server = server
        self.client = client

    def search(self, *, graph_id=None, name=None, metadata=None, limit=10, **kwargs) -> list:
        self.client.calls.append('assistants.search')
        found = [
            assistant
            for assistant in self.server.assistants.values()
            if graph_id in (None, assistant['graph_id'])
            and name in (None, assistant['name'])
            and _matches(assistant['metadata'], metadata)
        ]
        return _as_json(found[:limit])

    def create(self, graph_id, config=None, *, context=None, name=None, metadata=None, **kwargs):
        self.client.calls.append('assistants.create')
        if graph_id not in self.server.graphs:
            raise AssertionError(f'The fake server has no graph called {graph_id!r}.')

        assistant_id = str(uuid.uuid4())
        self.server.assistants[assistant_id] = {
            'assistant_id': assistant_id,
            'graph_id': graph_id,
            'name': name or 'Untitled',
            'context': dict(context or {}),
            'metadata': dict(metadata or {}),
        }
        return _as_json(self.server.assistants[assistant_id])

    def get(self, assistant_id: str, **kwargs) -> dict:
        self.client.calls.append('assistants.get')
        return _as_json(self.server.assistant(assistant_id))


class FakeThreads:
    def __init__(self, server: FakeServer, client):
        self.server = server
        self.client = client

    def with_values(self, thread: dict) -> dict:
        values = self.server.result(thread['thread_id']) if thread['graph_id'] else None
        return _as_json({**thread, 'values': values})

    def create(self, *, metadata=None, **kwargs) -> dict:
        self.client.calls.append('threads.create')
        return self.with_values(self.server.new_thread(metadata))

    def search(self, *, metadata=None, limit=10, **kwargs) -> list:
        self.client.calls.append('threads.search')
        newest_first = reversed(list(self.server.threads.values()))
        found = [thread for thread in newest_first if _matches(thread['metadata'], metadata)]
        return [self.with_values(thread) for thread in found[:limit]]

    def get(self, thread_id: str, **kwargs) -> dict:
        self.client.calls.append('threads.get')
        return self.with_values(self.server.thread(thread_id))

    def get_state(self, thread_id: str, **kwargs) -> dict:
        self.client.calls.append('threads.get_state')
        thread = self.server.thread(thread_id)
        if thread['graph_id'] is None:
            return {'values': {}, 'next': [], 'tasks': []}

        graph = self.server.graphs[thread['graph_id']]
        snapshot = graph.get_state({'configurable': {'thread_id': thread_id}})
        tasks = [
            {'id': task.id, 'name': task.name, 'interrupts': list(task.interrupts)}
            for task in snapshot.tasks
        ]
        state = {'values': snapshot.values, 'next': list(snapshot.next), 'tasks': tasks}
        return _as_json(state)

    def delete(self, thread_id: str, **kwargs) -> None:
        self.client.calls.append('threads.delete')
        self.server.threads.pop(thread_id, None)


class FakeRuns:
    def __init__(self, server: FakeServer, client):
        self.server = server
        self.client = client

    def start(self, thread_id, assistant_id) -> str:
        """Make a thread for a run without one, and note the graph it runs."""
        if thread_id is None:
            thread_id = self.server.new_thread({})['thread_id']

        thread = self.server.thread(thread_id)
        thread['graph_id'] = self.server.assistant(assistant_id)['graph_id']
        return thread_id

    def wait(self, thread_id, assistant_id, *, input=None, command=None, context=None, **kwargs):
        self.client.calls.append('runs.wait')
        thread_id = self.start(thread_id, assistant_id)
        for _ in self.server.run_graph(thread_id, assistant_id, input, command, context, 'values'):
            pass

        return self.server.result(thread_id)

    def stream(
        self,
        thread_id,
        assistant_id,
        *,
        input=None,
        command=None,
        context=None,
        stream_mode='values',
        **kwargs,
    ):
        self.client.calls.append('runs.stream')
        thread_id = self.start(thread_id, assistant_id)
        run_id = str(uuid.uuid4())
        yield StreamPart('metadata', {'run_id': run_id, 'attempt': 1})
        parts = self.server.run_graph(thread_id, assistant_id, input, command, context, stream_mode)
        for part in parts:
            if isinstance(stream_mode, str):
                yield StreamPart(stream_mode, _as_json(part))
            else:
                mode, data = part
                yield StreamPart(mode, _as_json(data))

        yield StreamPart('end', {'run_id': run_id, 'status': 'success'})

    def create(self, thread_id, assistant_id, *, input=None, command=None, context=None, **kwargs):
        """A background run. The fake runs it at once, but answers like the
        real server: the run is 'pending', and join() gets its result."""
        self.client.calls.append('runs.create')
        thread_id = self.start(thread_id, assistant_id)
        run_id = str(uuid.uuid4())
        run = {'run_id': run_id, 'thread_id': thread_id, 'status': 'pending'}
        for _ in self.server.run_graph(thread_id, assistant_id, input, command, context, 'values'):
            pass

        self.server.runs[run_id] = {**run, 'status': 'success'}
        return dict(run)

    def join(self, thread_id: str, run_id: str, **kwargs) -> dict:
        self.client.calls.append('runs.join')
        return self.server.result(thread_id)

    def get(self, thread_id: str, run_id: str, **kwargs) -> dict:
        self.client.calls.append('runs.get')
        return dict(self.server.runs[run_id])


class FakeCrons:
    def __init__(self, server: FakeServer, client):
        self.server = server
        self.client = client

    def add(self, assistant_id, thread_id, schedule, input, context) -> dict:
        assistant = self.server.assistant(assistant_id)
        cron_id = str(uuid.uuid4())
        self.server.crons[cron_id] = {
            'cron_id': cron_id,
            'assistant_id': assistant['assistant_id'],
            'thread_id': thread_id,
            'schedule': schedule,
            'payload': {'input': input, 'context': context},
        }
        return _as_json(self.server.crons[cron_id])

    def create(self, assistant_id, *, schedule, input=None, context=None, **kwargs) -> dict:
        self.client.calls.append('crons.create')
        return self.add(assistant_id, None, schedule, input, context)

    def create_for_thread(
        self, thread_id, assistant_id, *, schedule, input=None, context=None, **kwargs
    ) -> dict:
        self.client.calls.append('crons.create_for_thread')
        self.server.thread(thread_id)
        return self.add(assistant_id, thread_id, schedule, input, context)

    def search(self, *, assistant_id=None, thread_id=None, limit=10, **kwargs) -> list:
        self.client.calls.append('crons.search')
        if assistant_id is not None and assistant_id not in self.server.assistants:
            raise AssertionError('crons.search() needs an assistant_id, not a graph name.')

        found = [
            cron
            for cron in self.server.crons.values()
            if assistant_id in (None, cron['assistant_id'])
            and thread_id in (None, cron['thread_id'])
        ]
        return _as_json(found[:limit])

    def delete(self, cron_id: str, **kwargs) -> None:
        self.client.calls.append('crons.delete')
        self.server.crons.pop(cron_id, None)

    def fire(self, cron_id: str) -> dict:
        """Fake only: run the cron now, as the server would at its time."""
        cron = self.server.crons[cron_id]
        payload = cron['payload']
        return self.client.runs.wait(
            cron['thread_id'],
            cron['assistant_id'],
            input=payload['input'],
            context=payload['context'],
        )


class FakeStore:
    def __init__(self, server: FakeServer, client):
        self.server = server
        self.client = client

    def put_item(self, namespace, /, key: str, value: dict, **kwargs) -> None:
        self.client.calls.append('store.put_item')
        self.server.memory.put(tuple(namespace), key, value)

    def get_item(self, namespace, /, key: str, **kwargs) -> dict | None:
        self.client.calls.append('store.get_item')
        item = self.server.memory.get(tuple(namespace), key)
        return _as_json(item.dict()) if item else None

    def search_items(self, namespace_prefix, /, limit=10, **kwargs) -> dict:
        self.client.calls.append('store.search_items')
        items = self.server.memory.search(tuple(namespace_prefix), limit=limit)
        return {'items': _as_json([item.dict() for item in items])}


class FakeClient:
    """Stands in for get_sync_client(): the same methods, run right here.

    .calls lists every method called, like 'runs.wait', in order."""

    def __init__(self, graphs: dict, user: str | None = None):
        self.calls = []
        self.server = FakeServer(graphs, user)
        self.assistants = FakeAssistants(self.server, self)
        self.threads = FakeThreads(self.server, self)
        self.runs = FakeRuns(self.server, self)
        self.crons = FakeCrons(self.server, self)
        self.store = FakeStore(self.server, self)


@pytest.fixture
def fake_client():
    """Make a fake LangGraph server and its client, serving the graphs you
    give it by name, like the graphs in langgraph.json (week 16). Pass a
    user to run every graph as that player, as the server's auth would.

    Usage in a test:
        client = fake_client({'baker': baker.build_graph(fake_model('Two loaves!'))})
        client.runs.wait(None, 'baker', input={'order': 'bread'})
    """

    def _make(graphs: dict, user: str | None = None) -> FakeClient:
        return FakeClient(graphs, user)

    return _make


# ---------- The expert challenges ----------
#
# A challenge is yours to design, so its tests can only rely on what the
# brief fixes: the names in your code that it lists, and the kit's schemas.
# Your code asks the model for one schema at a time, with
# with_structured_output(), and scripted_model answers by that schema.


def _forget_challenges() -> None:
    """Remove every module Python has imported from a challenge's folders,
    so each test gets a fresh copy of yours, or of the reference one."""
    root = str(REPO_ROOT / 'expert_challenges')
    stale = [
        name
        for name, module in sys.modules.items()
        if (getattr(module, '__file__', None) or '').startswith(root)
    ]
    for name in stale:
        del sys.modules[name]


@pytest.fixture
def challenge(request, use_solutions):
    """Import a module from this challenge: yours, from starter/, or the
    reference one, from solutions/ with --solutions.

    Usage in a test: research = challenge('research')
    """
    folder = _day_dir(request) / ('solutions' if use_solutions else 'starter')

    def _import(module_name: str):
        _forget_challenges()
        sys.path.insert(0, str(folder))
        try:
            return importlib.import_module(module_name)
        finally:
            sys.path.remove(str(folder))

    yield _import
    _forget_challenges()


class ScriptedModel(FakeModel):
    """A fake chat model that answers with answer(schema, text): schema is
    the name of the class asked for with with_structured_output(), or ''
    for a plain call, and text is every message sent, joined by new lines.

    Every call is noted in .calls, as (schema, text), by this model and by
    every copy with_structured_output() makes of it. delay makes each call
    take that many seconds, like a real model."""

    answer: Callable | None = None
    calls: list = Field(default_factory=list)
    asking_for: str = ''
    delay: float = 0

    def bind_tools(self, tools, **kwargs):
        # A copy for each schema, so calls that run in parallel can each
        # ask for a different one. The copy shares .calls with this model.
        names = [getattr(tool, 'name', getattr(tool, '__name__', '')) for tool in tools]
        return self.model_copy(update={'asking_for': names[0] if names else ''})

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        text = '\n'.join(message.text for message in messages)
        self.calls.append((self.asking_for, text))
        if self.delay:
            time.sleep(self.delay)

        reply = self.answer(self.asking_for, text)
        if isinstance(reply, Exception):
            raise reply

        return ChatResult(generations=[ChatGeneration(message=as_message(reply))])

    def asked_for(self, schema: str) -> list[str]:
        """The text of every call that asked for this schema, in order."""
        return [text for asked, text in self.calls if asked == schema]


@pytest.fixture
def scripted_model():
    """Make a fake model that answers each call with answer(schema, text),
    for the expert challenges. A reply can be anything fake_model() takes.

    Usage in a test:
        def answer(schema, text):
            if schema == 'Plan':
                return Plan(sub_questions=['Who built the gate?'])
            ...

        model = scripted_model(answer)
    """

    def _make(answer: Callable, delay: float = 0) -> ScriptedModel:
        return ScriptedModel(messages=iter([]), answer=answer, delay=delay)

    return _make
