"""Day 3, exercise 1: the library. (Reference solution)

At the Grafholt library, the librarian finds books, and the archivist
keeps the old maps. A reader talks to the library over several turns,
and whoever they were last talking to keeps talking. Write the handoff
tool and the router. The rest is done for you.

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it, after setting up .env:
    uv run exercises/ex1_the_library.py
"""

from typing import Literal

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from grafholt.llm import get_model

READER_SAYS = [
    'Do you have a book about the Hedge Maze?',
    'Is there an old map of the Crypt, too?',
    'Which way is the Crypt from the North Gate on it?',
]
BOOKS = {'hedge maze': 'Lost Among the Hedges, on shelf 3'}
MAPS = {'crypt': 'The Crypt lies east of the Whispering Wood, north of the North Gate.'}
MAX_HANDOFFS = 2

LIBRARIAN_PROMPT = (
    'You are the librarian in Grafholt. Use find_book to find books. If the reader asks '
    "about maps, don't answer it yourself: call transfer_to_archivist straight away, and the "
    'archivist takes over. Never just say you will pass them on. Otherwise answer in one or '
    'two sentences.'
)
ARCHIVIST_PROMPT = (
    'You are the archivist in Grafholt. Use find_map to read old maps, and answer from what '
    "it says. If the reader asks about books, don't answer it yourself: call "
    'transfer_to_librarian straight away, and the librarian takes over. Never just say you '
    'will pass them on. Otherwise answer in one or two sentences.'
)


@tool
def find_book(subject: str) -> str:
    """Find a book about a subject."""
    for key, book in BOOKS.items():
        if key in subject.lower():
            return book

    return f'No book about {subject}.'


@tool
def find_map(place: str) -> str:
    """Read the old map of a place."""
    for key, note in MAPS.items():
        if key in place.lower():
            return note

    return f'No map of {place}.'


class LibraryState(MessagesState):
    active: str


def handoffs_so_far(messages: list[BaseMessage]) -> int:
    """Done for you. How many handoffs since the reader last spoke."""
    count = 0
    for message in reversed(messages):
        if message.type == 'human':
            break

        if message.type == 'tool' and message.name.startswith('transfer_to_'):
            count += 1

    return count


def make_handoff(agent_name: str):
    """Return a tool that hands the reader to another agent, and makes
    that agent the active one.

    It's day 2's handoff tool, with one more key in the update. Decorate
    the inner function with:
        @tool(f'transfer_to_{agent_name}', description=f'Pass the reader to the {agent_name}.')

    1. At MAX_HANDOFFS or more, return the string
       'No more handing on. Answer the reader yourself.'
    2. Otherwise make the ToolMessage, with the text
       f'Passed to the {agent_name}. You are the {agent_name} now: answer the reader yourself, with your own tools.',
       with tool_call_id=runtime.tool_call_id and name=f'transfer_to_{agent_name}'.
    3. Return Command(goto=agent_name, graph=Command.PARENT, update=...).
       The update has 'messages', the agent's own last message then the
       ToolMessage, and 'active', set to agent_name."""

    @tool(f'transfer_to_{agent_name}', description=f'Pass the reader to the {agent_name}.')
    def handoff(runtime: ToolRuntime) -> Command | str:
        if handoffs_so_far(runtime.state['messages']) >= MAX_HANDOFFS:
            return 'No more handing on. Answer the reader yourself.'

        done = ToolMessage(
            f'Passed to the {agent_name}. You are the {agent_name} now: answer the reader yourself, with your own tools.',
            tool_call_id=runtime.tool_call_id,
            name=f'transfer_to_{agent_name}',
        )
        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={'messages': [runtime.state['messages'][-1], done], 'active': agent_name},
        )

    return handoff


def route_to_active(state: LibraryState) -> Literal['librarian', 'archivist']:
    """A router, for the start of every turn. Return the active agent,
    state['active']. A new reader has no 'active' yet: then return
    'librarian'."""
    return state.get('active', 'librarian')


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    """Done for you."""
    librarian = create_agent(
        model,
        [find_book, make_handoff('archivist')],
        system_prompt=LIBRARIAN_PROMPT,
        name='librarian',
    )
    archivist = create_agent(
        model,
        [find_map, make_handoff('librarian')],
        system_prompt=ARCHIVIST_PROMPT,
        name='archivist',
    )

    builder = StateGraph(LibraryState)
    builder.add_node('librarian', librarian, destinations=('archivist',))
    builder.add_node('archivist', archivist, destinations=('librarian',))
    builder.add_conditional_edges(START, route_to_active)
    builder.add_edge('librarian', END)
    builder.add_edge('archivist', END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph(get_model())
    config = {'configurable': {'thread_id': 'reader-1'}}
    for words in READER_SAYS:
        print(f'Reader: {words}')
        result = graph.invoke({'messages': [HumanMessage(words)]}, config)
        reply = result['messages'][-1]
        print(f'  {reply.name}: {reply.text}')


if __name__ == '__main__':
    main()
