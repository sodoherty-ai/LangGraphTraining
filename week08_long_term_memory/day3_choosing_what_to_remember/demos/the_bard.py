"""Day 3 demo: the bard who takes notes.

Run it from this day's folder, after setting up .env:
    uv run demos/the_bard.py

The bard is an agent with two memory tools. It decides for itself when
something is worth writing down, and when to look back through its notes.
You visit twice, on two threads. The numbered comments match the lesson.
"""

from dataclasses import dataclass
from uuid import uuid4

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

from lanternfell.embeddings import memory_index
from lanternfell.llm import get_model
from lanternfell.notes import check_note
from lanternfell.show import run_and_show

MAX_TURNS = 4
SYSTEM_PROMPT = (
    'You are a travelling bard at the Lantern Inn. You write songs about your listeners. '
    'When a listener tells you something about themselves worth putting in a song, save '
    'it with remember. At the start of a conversation, use recall to look up what you '
    'know about them. Answer in one or two short sentences.'
)


# 1. Who is listening comes in the context, as on day 1.
@dataclass
class Context:
    listener: str


def notes_namespace(listener: str) -> tuple[str, ...]:
    return ('bard', listener.lower(), 'notes')


# 2. A tool reaches the store through runtime.store, and the context
#    through runtime.context, just as a node does.
@tool
def remember(fact: str, runtime: ToolRuntime[Context]) -> str:
    """Save one short fact about the listener, to use in a song later."""

    # Checked before it's saved, as in the barkeep: no orders, nothing long.
    note = check_note(fact)
    if note is None:
        return 'Not noted: a fact should be short, and about the listener.'

    runtime.store.put(notes_namespace(runtime.context.listener), str(uuid4()), {'text': note})
    return f'Noted: {note}'


@tool
def recall(about: str, runtime: ToolRuntime[Context]) -> str:
    """Look up what you know about the listener. about is what you want to
    know, like 'their name' or 'their adventures'."""
    found = runtime.store.search(notes_namespace(runtime.context.listener), query=about, limit=5)
    return '\n'.join(item.value['text'] for item in found) or 'Nothing noted yet.'


def build_agent(model: BaseChatModel, store: BaseStore) -> CompiledStateGraph:
    # 3. create_agent() takes a store and a context_schema, like compile().
    return create_agent(
        model,
        [remember, recall],
        system_prompt=SYSTEM_PROMPT,
        context_schema=Context,
        checkpointer=InMemorySaver(),
        store=store,
    )


def visit(agent: CompiledStateGraph, thread: str) -> None:
    config = {'configurable': {'thread_id': thread}}
    context = Context(listener='traveller')
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break

        start = {'messages': [HumanMessage(said)]}
        run_and_show(agent, start, name='Bard', config=config, context=context)
        print()


def main() -> None:
    # 4. The notes are searched by meaning, with day 2's embeddings.
    store = InMemoryStore(index=memory_index())
    agent = build_agent(get_model(), store)
    print('Tell the bard about your adventures. Press Enter on an empty line to leave.\n')
    visit(agent, 'first-visit')
    print('A week later, you come back (a new thread). Ask the bard for a song.\n')
    visit(agent, 'second-visit')


if __name__ == '__main__':
    main()
