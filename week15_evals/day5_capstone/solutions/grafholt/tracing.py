"""See inside a run: which nodes ran, which model and tool calls they made,
how long each took, and how many tokens each used.

You don't need to change this file. Week 15, day 1 walks through how it
works. Use it by passing a Tracer as a callback in the config:

    from grafholt.tracing import Tracer

    tracer = Tracer()
    graph.invoke(start, {'callbacks': [tracer]})
    tracer.print_tree()
    tracer.save('traces.jsonl')

To show a saved run again, later:

    for record in load_traces('traces.jsonl'):
        Tracer.from_saved(record).print_tree()

LangSmith does the same job, on its website, with no code at all: see
week 15, day 1. This file is the local version, so you can see every
step without an account.
"""

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage

PREVIEW = 60  # how many characters of each input and output to show


@dataclass
class Span:
    """One step of a run: a graph, a node, a model call or a tool call."""

    span_id: str
    parent_id: str | None
    kind: str  # 'graph', 'node', 'model' or 'tool'
    name: str
    started: float
    seconds: float = 0.0
    tokens: int = 0
    inputs: Any = None
    outputs: Any = None
    error: str = ''
    metadata: dict = field(default_factory=dict)


def plain(value: Any) -> Any:
    """Turn a run's inputs or outputs into plain data that JSON can save.
    Messages become {'type': ..., 'text': ...}, and anything unusual
    becomes its text."""
    if isinstance(value, BaseMessage):
        message = {'type': value.type, 'text': value.text}
        calls = getattr(value, 'tool_calls', None)
        if calls:
            message['tool_calls'] = [{'name': call['name'], 'args': call['args']} for call in calls]

        return message

    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}

    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


def preview(value: Any) -> str:
    """A short, one-line look at some inputs or outputs."""
    text = json.dumps(plain(value), ensure_ascii=False)
    return text if len(text) <= PREVIEW else text[: PREVIEW - 3] + '...'


class Tracer(BaseCallbackHandler):
    """A callback handler that records every graph, node, model call and
    tool call in a run, as a tree of Spans."""

    def __init__(self):
        self.spans: dict[str, Span] = {}
        self.parents: dict[str, str | None] = {}  # every run's parent, kept or not

    @classmethod
    def from_saved(cls, record: dict) -> Tracer:
        """A tracer holding one run read back with load_traces(), so
        print_tree() can show it again, indented as a tree."""
        tracer = cls()
        for saved in record['spans']:
            tracer.spans[saved['span_id']] = Span(**saved)

        return tracer

    # ---------- Finding where a span belongs ----------

    def kept_parent(self, parent_run_id: UUID | None) -> str | None:
        """The nearest parent that's a span. LangChain also reports small
        runs that aren't worth showing, like routers: skip past those."""
        parent = str(parent_run_id) if parent_run_id else None
        while parent is not None and parent not in self.spans:
            parent = self.parents.get(parent)

        return parent

    def start(self, run_id: UUID, parent_run_id: UUID | None, kind: str, name: str, **extra):
        span_id = str(run_id)
        self.parents[span_id] = str(parent_run_id) if parent_run_id else None
        self.spans[span_id] = Span(
            span_id=span_id,
            parent_id=self.kept_parent(parent_run_id),
            kind=kind,
            name=name,
            started=time.monotonic(),
            **extra,
        )

    def finish(self, run_id: UUID, outputs: Any = None, error: str = '') -> None:
        span = self.spans.get(str(run_id))
        if span is None:
            return

        span.seconds = time.monotonic() - span.started
        span.outputs = plain(outputs)
        span.error = error

    # ---------- Graphs and nodes ----------

    def on_chain_start(
        self, serialized, inputs, *, run_id, parent_run_id=None, metadata=None, **kwargs
    ):
        name = kwargs.get('name') or ''
        node = (metadata or {}).get('langgraph_node')
        if parent_run_id is None or name == 'LangGraph':
            kind = 'graph'
        elif name == node:
            kind = 'node'
        else:
            # A router or other small step: remember its parent, but don't show it.
            self.parents[str(run_id)] = str(parent_run_id)
            return

        # LangChain adds metadata of its own, named lang... and ls_...: leave that out.
        user_metadata = {
            key: value
            for key, value in (metadata or {}).items()
            if not key.startswith(('lang', 'ls_'))
        }
        self.start(
            run_id,
            parent_run_id,
            kind,
            name or 'graph',
            inputs=plain(inputs),
            metadata=plain(user_metadata),
        )

    def on_chain_end(self, outputs, *, run_id, **kwargs):
        self.finish(run_id, outputs)

    def on_chain_error(self, error, *, run_id, **kwargs):
        self.finish(run_id, error=f'{type(error).__name__}: {error}')

    # ---------- Model calls ----------

    def on_chat_model_start(
        self, serialized, messages, *, run_id, parent_run_id=None, metadata=None, **kwargs
    ):
        model = (metadata or {}).get('ls_model_name') or (serialized or {}).get('name', 'model')
        self.start(run_id, parent_run_id, 'model', str(model), inputs=plain(messages[0]))
        span = self.spans[str(run_id)]
        span.metadata = {'last_message': span.inputs[-1] if span.inputs else None}

    def on_llm_end(self, response, *, run_id, **kwargs):
        message = response.generations[0][0].message
        self.finish(run_id, message)
        usage = getattr(message, 'usage_metadata', None) or {}
        span = self.spans.get(str(run_id))
        if span is not None:
            span.tokens = usage.get('total_tokens', 0)

    def on_llm_error(self, error, *, run_id, **kwargs):
        self.finish(run_id, error=f'{type(error).__name__}: {error}')

    # ---------- Tool calls ----------

    def on_tool_start(
        self, serialized, input_str, *, run_id, parent_run_id=None, inputs=None, **kwargs
    ):
        name = (serialized or {}).get('name') or kwargs.get('name') or 'tool'
        self.start(run_id, parent_run_id, 'tool', name, inputs=plain(inputs or input_str))

    def on_tool_end(self, output, *, run_id, **kwargs):
        # A tool can return a Command (week 5): its message holds what the tool said.
        update = getattr(output, 'update', None)
        if isinstance(update, dict) and update.get('messages'):
            output = update['messages'][-1]

        self.finish(run_id, getattr(output, 'content', output))

    def on_tool_error(self, error, *, run_id, **kwargs):
        self.finish(run_id, error=f'{type(error).__name__}: {error}')

    # ---------- Reading the trace ----------

    def children(self, span_id: str | None) -> list[Span]:
        """The spans directly under this one, in the order they started."""
        found = [span for span in self.spans.values() if span.parent_id == span_id]
        return sorted(found, key=started_at)

    def roots(self) -> list[Span]:
        """The top of each run traced: one for each invoke()."""
        return self.children(None)

    def family(self, span: Span) -> list[Span]:
        """This span, and every span under it."""
        found = [span]
        for child in self.children(span.span_id):
            found += self.family(child)

        return found

    def total_tokens(self, span: Span) -> int:
        """The tokens used by this span and everything under it."""
        return span.tokens + sum(self.total_tokens(child) for child in self.children(span.span_id))

    def print_tree(self) -> None:
        """Print every run traced, as an indented tree."""
        for root in self.roots():
            self.print_span(root, depth=0)

    def print_span(self, span: Span, depth: int) -> None:
        tokens = self.total_tokens(span)
        details = f'{span.seconds:.2f}s'
        if tokens:
            details += f', {tokens} tokens'

        if span.error:
            details += f', failed: {span.error}'

        label = span.name if span.kind in ('graph', 'node') else f'{span.kind}: {span.name}'
        print(f'{"  " * depth}{label} ({details})')
        if span.kind == 'model':
            print(f'{"  " * depth}  last message in: {preview(span.metadata["last_message"])}')
            print(f'{"  " * depth}  out: {preview(span.outputs)}')
        elif span.kind == 'tool':
            print(f'{"  " * depth}  in:  {preview(span.inputs)}')
            print(f'{"  " * depth}  out: {preview(span.outputs)}')

        for child in self.children(span.span_id):
            self.print_span(child, depth + 1)

    def save(self, path: str | Path) -> None:
        """Add each run traced to a file, one JSON line per run, with
        all its spans. Open it in any text editor."""
        with Path(path).open('a', encoding='utf-8') as file:
            for root in self.roots():
                record = {
                    'name': root.name,
                    'inputs': root.inputs,
                    'outputs': root.outputs,
                    'seconds': round(root.seconds, 3),
                    'tokens': self.total_tokens(root),
                    'metadata': root.metadata,
                    'spans': [asdict(span) for span in self.family(root)],
                }
                file.write(json.dumps(record, ensure_ascii=False) + '\n')


def started_at(span: Span) -> float:
    """Sorts spans by when they started."""
    return span.started


def load_traces(path: str | Path) -> list[dict]:
    """Read back the runs saved with Tracer.save()."""
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    return [json.loads(line) for line in lines if line.strip()]
