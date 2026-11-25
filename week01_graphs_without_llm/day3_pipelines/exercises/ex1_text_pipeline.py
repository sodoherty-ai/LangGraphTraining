"""Day 3, exercise 1: a three-step text pipeline.

Build a graph that runs three nodes in order:

    START -> clean -> count -> summarise -> END

Each function below has its own instructions. Work from top to bottom.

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
    """Turn state['raw'] into state['clean'].

    Lowercase it, collapse every run of whitespace (spaces, tabs, newlines)
    into a single space, and strip the ends.

        '  The   quick\\nFox '  ->  'the quick fox'
    """
    # TODO
    raise NotImplementedError


def count(state: TextState) -> dict:
    """From state['clean'], set three keys.

    word_count    number of words
    char_count    len() of the clean text
    longest_word  the longest word. On a tie, the one that appears first.
                  Empty string if there are no words.
    """
    # TODO
    raise NotImplementedError


def summarise(state: TextState) -> dict:
    """Set state['summary'] to exactly:

        '<word_count> words, <char_count> characters, longest word: <longest_word>'

    For example '3 words, 13 characters, longest word: quick'.
    If there is no longest word, use '-' in its place.
    """
    # TODO
    raise NotImplementedError


def build_graph() -> CompiledStateGraph:
    """Add the three nodes, wire START -> clean -> count -> summarise -> END,
    and return the COMPILED graph."""
    # TODO
    raise NotImplementedError


def main() -> None:
    print(build_graph().invoke({'raw': '  The   quick brown\nFox  '}))


if __name__ == '__main__':
    main()
