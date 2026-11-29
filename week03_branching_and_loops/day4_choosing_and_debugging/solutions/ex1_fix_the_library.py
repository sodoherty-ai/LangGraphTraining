"""Day 4, exercise 1: fix the library. (Reference solution)

A library helper handles three kinds of request:

    START -> read_request -> (route_request) -> borrow | return_book | ask_librarian
    borrow -> stamp_card or waitlist          (borrow returns a Command)
    return_book -> return_book again, or END  (one book each time round)

It has three bugs. Each one is described in the docstring of the
function where it shows up. Use the tools from today's lesson to find
them: draw the graph, and stream it to see the path it takes.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command


class LibraryState(TypedDict, total=False):
    request: str
    on_shelf: bool  # is the book the reader wants on the shelf?
    books: list[str]  # books still to return
    returned: Annotated[list[str], operator.add]
    stamps: Annotated[int, operator.add]
    reply: str


def read_request(state: LibraryState) -> dict:
    return {'request': state['request'].strip().lower()}


def route_request(state: LibraryState) -> Literal['borrow', 'return_book', 'ask_librarian']:
    """Bug 1: asking to 'return' does nothing at all. There's no error,
    and the graph stops after read_request. (Hint: two things are wrong
    here, and fixing one turns the silence into an error.)"""
    if state['request'] == 'borrow':
        return 'borrow'

    if state['request'] == 'return':
        return 'return_book'

    return 'ask_librarian'


def borrow(state: LibraryState) -> Command[Literal['stamp_card', 'waitlist']]:
    """Bug 2: when the book isn't on the shelf, the graph crashes with
        InvalidUpdateError: At key 'reply': Can receive only one value per step.
    waitlist and stamp_card both ran in the same step, and both set
    'reply'. But stamp_card should never run here. The bug isn't in this
    function. Look at the drawing."""
    if state['on_shelf']:
        return Command(goto='stamp_card')

    return Command(goto='waitlist')


def stamp_card(state: LibraryState) -> dict:
    return {'stamps': 1, 'reply': 'Enjoy the book.'}


def waitlist(state: LibraryState) -> dict:
    return {'reply': 'You are on the waitlist.'}


def return_book(state: LibraryState) -> dict:
    """Bug 3: returning books never finishes, and the same book is
    returned over and over. Each time round, this node should take the
    FIRST book off `books` and add it to `returned`."""
    return {'books': state['books'][1:], 'returned': [state['books'][0]]}


def route_returns(state: LibraryState) -> Literal['return_book', '__end__']:
    if state['books']:
        return 'return_book'

    return END


def ask_librarian(state: LibraryState) -> dict:
    return {'reply': 'A librarian will be with you soon.'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(LibraryState)
    for node in [read_request, borrow, stamp_card, waitlist, return_book, ask_librarian]:
        builder.add_node(node)

    builder.add_edge(START, 'read_request')
    builder.add_conditional_edges('read_request', route_request)
    builder.add_edge('stamp_card', END)
    builder.add_edge('waitlist', END)
    builder.add_conditional_edges('return_book', route_returns)
    builder.add_edge('ask_librarian', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    print(graph.invoke({'request': 'borrow', 'on_shelf': True}))
    print(graph.invoke({'request': 'borrow', 'on_shelf': False}))
    print(graph.invoke({'request': 'return', 'books': ['Dune', 'Emma']}, {'recursion_limit': 10}))
