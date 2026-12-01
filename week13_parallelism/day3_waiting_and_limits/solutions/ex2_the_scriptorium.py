"""Day 3, exercise 2: the scriptorium.

The Grafholt library wants a one-line blurb for every new book. A scribe,
a model, writes each one, and the scribes work at the same time. But the
scriptorium has only a few desks. Write the router that sends each book
to a scribe, and copy_all(), which runs the graph with a limit on how
many scribes work at once.

    START -> write_blurb (one for each book, a few at a time) -> END

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_scriptorium.py
"""

import operator
from dataclasses import dataclass
from typing import Annotated, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

from grafholt.llm import get_model

BOOKS = [
    'A History of the North Gate',
    'Herbs of the Whispering Wood',
    'The Ferryman and the Flood',
    'Wolves, and How to Avoid Them',
    'One Hundred Pies',
    'The Lost Crown of Stonebridge',
]
DESKS = 2  # how many scribes can work at once
SCRIBE_PROMPT = (
    'You are a scribe at the Grafholt library. Write a one-sentence blurb, under 25 words, '
    'for the book whose title you are given. Reply with the blurb only.'
)


@dataclass
class Context:
    model: BaseChatModel


class LibraryState(TypedDict):
    books: list[str]
    blurbs: Annotated[
        dict[str, str], operator.or_
    ]  # merges dicts: each scribe writes its own title


class Book(TypedDict):
    title: str


def route_books(state: LibraryState) -> list[Send]:
    """Return one Send('write_blurb', {'title': title}) for each book in state['books']."""
    return [Send('write_blurb', {'title': title}) for title in state['books']]


def write_blurb(book: Book, runtime: Runtime[Context]) -> dict:
    """Done for you. One scribe writes one blurb."""
    reply = runtime.context.model.invoke(
        [SystemMessage(SCRIBE_PROMPT), HumanMessage(book['title'])]
    )
    return {'blurbs': {book['title']: reply.text.strip()}}


def build_graph() -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(LibraryState, context_schema=Context)
    builder.add_node('write_blurb', write_blurb)
    builder.add_conditional_edges(START, route_books, ['write_blurb'])
    builder.add_edge('write_blurb', END)
    return builder.compile()


def copy_all(books: list[str], model: BaseChatModel, desks: int) -> dict[str, str]:
    """Run the graph for these books, with at most `desks` scribes at once.

    Invoke build_graph() with:
    - the input {'books': books, 'blurbs': {}}
    - context=Context(model=model)
    - a config dict as the second argument: {'max_concurrency': desks}
    Return the result's 'blurbs'."""
    result = build_graph().invoke(
        {'books': books, 'blurbs': {}}, {'max_concurrency': desks}, context=Context(model=model)
    )
    return result['blurbs']


def main() -> None:
    blurbs = copy_all(BOOKS, get_model(), DESKS)
    for title in BOOKS:
        print(f'{title}: {blurbs[title]}')


if __name__ == '__main__':
    main()
