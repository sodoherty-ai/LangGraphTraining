"""Day 3, exercise 2: the quartermaster's notebook.

The quartermaster is an agent that keeps a notebook for each scout: what
they asked to be sent, and what they reported. It decides for itself
when to write a note, with a tool, and when to read them back.

Check your work, from this day's folder:
    uv run pytest -k ex2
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

from lanternfell.llm import get_model
from lanternfell.notes import check_note
from lanternfell.show import run_and_show

MAX_TURNS = 4
MAX_NOTES = 20
EMPTY = 'The notebook is empty.'
NOT_WRITTEN = 'Not written: a note should be short, and about the scout.'
SYSTEM_PROMPT = (
    'You are the quartermaster of the Lanternfell watch. Write down anything a scout '
    'reports or asks for with write_note, one note at a time. Use read_notes when '
    'you need to know what they told you before. Answer in one or two short sentences.'
)


@dataclass
class Context:
    scout: str


def notebook(scout: str) -> tuple[str, ...]:
    """Done for you. Where a scout's notes are kept."""
    return ('quartermaster', scout.lower(), 'notes')


@tool
def write_note(note: str, runtime: ToolRuntime[Context]) -> str:
    """Write one short note in the scout's notebook."""

    # The docstring above is for the model, so your instructions are here.
    #
    # First check the note with check_note(note), from lanternfell.notes.
    # If it gives None, return NOT_WRITTEN and save nothing. If not, put
    # {'text': checked} in the store (runtime.store), where checked is what
    # check_note() gave back, in the namespace notebook(scout), where scout
    # is runtime.context.scout. Give it a new str(uuid4()) key.
    # Return f'Written down: {checked}'
    checked = check_note(note)
    if checked is None:
        return NOT_WRITTEN

    runtime.store.put(notebook(runtime.context.scout), str(uuid4()), {'text': checked})
    return f'Written down: {checked}'


@tool
def read_notes(runtime: ToolRuntime[Context]) -> str:
    """Read every note in the scout's notebook, oldest first."""

    # Search the scout's notebook, with limit=MAX_NOTES. Sort the items by
    # .created_at, and return their texts, one per line, joined with '\n'.
    # If there are none, return EMPTY.
    items = runtime.store.search(notebook(runtime.context.scout), limit=MAX_NOTES)
    notes = [item.value['text'] for item in sorted(items, key=lambda item: item.created_at)]
    return '\n'.join(notes) or EMPTY


def build_agent(model: BaseChatModel, store: BaseStore) -> CompiledStateGraph:
    """Make the agent with create_agent(): the model, [write_note, read_notes],
    the SYSTEM_PROMPT, context_schema=Context, checkpointer=InMemorySaver(),
    and the store."""
    return create_agent(
        model,
        [write_note, read_notes],
        system_prompt=SYSTEM_PROMPT,
        context_schema=Context,
        checkpointer=InMemorySaver(),
        store=store,
    )


def visit(agent: CompiledStateGraph, thread: str) -> None:
    """Done for you. One visit: a short conversation on its own thread."""
    config = {'configurable': {'thread_id': thread}}
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break

        start = {'messages': [HumanMessage(said)]}
        run_and_show(agent, start, name='Quartermaster', config=config, context=Context('Wren'))
        print()


def main() -> None:
    agent = build_agent(get_model(), InMemoryStore())
    print('You are Wren, a scout. Report to the quartermaster, like:')
    print('Send two ropes to the east camp. Press Enter on an empty line to leave.\n')
    visit(agent, 'first-visit')
    print('The next morning, you come back (a new thread). Ask: What did I ask for?\n')
    visit(agent, 'second-visit')


if __name__ == '__main__':
    main()
