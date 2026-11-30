"""Day 2, exercise 1: the scribe. (Reference solution)

Lanternfell's post office takes letters by word of mouth. The scribe, a
graph of her own, writes the words out neatly on a scroll. She knows
words, lines and scrolls, not senders and messages, so a node in the
post office's graph translates between the two. Your code writes that node.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import textwrap
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

LINE_WIDTH = 30


class ScribeState(TypedDict):
    words: str
    lines: list[str]
    scroll: str


def rule_lines(state: ScribeState) -> dict:
    """Done for you. Break the words into lines no wider than LINE_WIDTH."""
    return {'lines': textwrap.wrap(state['words'], LINE_WIDTH)}


def ink(state: ScribeState) -> dict:
    """Done for you. Write the lines on a scroll, with a border."""
    border = '~' * LINE_WIDTH
    return {'scroll': '\n'.join([border, *state['lines'], border])}


def build_scribe() -> CompiledStateGraph:
    """Done for you. START -> rule_lines -> ink -> END"""
    builder = StateGraph(ScribeState)
    builder.add_node(rule_lines)
    builder.add_node(ink)
    builder.add_edge(START, 'rule_lines')
    builder.add_edge('rule_lines', 'ink')
    builder.add_edge('ink', END)
    return builder.compile()


class PostState(TypedDict):
    sender: str
    message: str
    letter: str


def write_letter(state: PostState) -> dict:
    """A node. Have the scribe write the letter.

    1. Invoke build_scribe() with one key, words:
           f'From {sender}: {message}'
       using the sender and message from the state.
    2. Return {'letter': ...} with the scroll from the scribe's result."""
    words = f'From {state["sender"]}: {state["message"]}'
    result = build_scribe().invoke({'words': words})
    return {'letter': result['scroll']}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> write_letter -> END"""
    builder = StateGraph(PostState)
    builder.add_node(write_letter)
    builder.add_edge(START, 'write_letter')
    builder.add_edge('write_letter', END)
    return builder.compile()


def main() -> None:
    message = 'The ferry is mended, and I will be home before the harvest festival.'
    result = build_graph().invoke({'sender': 'Wren', 'message': message})
    print(result['letter'])


if __name__ == '__main__':
    main()
