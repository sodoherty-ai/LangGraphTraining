"""Day 3, exercise 1: a three-step text pipeline.

Build a graph that runs three nodes in order:

    START -> clean -> count -> summarise -> END

clean
    Turn state['raw'] into state['clean']: lowercase, collapse every run of
    whitespace (spaces, tabs, newlines) into a single space, and strip the
    ends.  '  The   quick\\nFox ' -> 'the quick fox'

count
    From state['clean'], set:
      word_count    number of words
      char_count    len() of the clean text
      longest_word  the longest word. On a tie, the one that appears first.
                    Empty string if there are no words.

summarise
    Set state['summary'] to exactly:
      '<word_count> words, <char_count> characters, longest word: <longest_word>'
    If there is no longest word, use '-' in its place.
      e.g. '3 words, 13 characters, longest word: quick'

build_graph() must return the COMPILED graph.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TextState(TypedDict, total=False):
    raw: str
    clean: str
    word_count: int
    char_count: int
    longest_word: str
    summary: str


def clean(state: TextState) -> dict:
    # TODO
    raise NotImplementedError


def count(state: TextState) -> dict:
    # TODO
    raise NotImplementedError


def summarise(state: TextState) -> dict:
    # TODO
    raise NotImplementedError


def build_graph() -> CompiledStateGraph:
    # TODO: create a StateGraph, add the three nodes, wire the edges, compile.
    raise NotImplementedError


def main() -> None:
    print(build_graph().invoke({'raw': '  The   quick brown\nFox  '}))


if __name__ == '__main__':
    main()
