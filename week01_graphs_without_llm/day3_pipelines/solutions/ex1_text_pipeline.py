"""Day 3, exercise 1: a three-step text pipeline. (Reference solution)

Build a graph that runs three nodes in order:

    START -> clean -> count -> summarise -> END

Each function below has its own instructions. Work from top to bottom.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import re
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
    text = re.sub(r'\s+', ' ', state['raw']).strip().lower()
    return {'clean': text}


def count(state: TextState) -> dict:
    """From state['clean'], set three keys.

    word_count    number of words
    char_count    len() of the clean text
    longest_word  the longest word. On a tie, the one that appears first.
                  Empty string if there are no words.
    """
    words = state['clean'].split()
    return {
        'word_count': len(words),
        'char_count': len(state['clean']),
        # max() keeps the first one it sees on a tie, which is what we want.
        'longest_word': max(words, key=len) if words else '',
    }


def summarise(state: TextState) -> dict:
    """Set state['summary'] to exactly:

        '<word_count> words, <char_count> characters, longest word: <longest_word>'

    For example '3 words, 13 characters, longest word: quick'.
    If there is no longest word, use '-' in its place.
    """
    return {
        'summary': (
            f'{state['word_count']} words, {state['char_count']} characters, '
            f'longest word: {state['longest_word'] or '-'}'
        )
    }


def build_graph() -> CompiledStateGraph:
    """Add the three nodes, wire START -> clean -> count -> summarise -> END,
    and return the COMPILED graph."""
    builder = StateGraph(TextState)
    builder.add_node('clean', clean)
    builder.add_node('count', count)
    builder.add_node('summarise', summarise)
    builder.add_edge(START, 'clean')
    builder.add_edge('clean', 'count')
    builder.add_edge('count', 'summarise')
    builder.add_edge('summarise', END)
    return builder.compile()


def main() -> None:
    print(build_graph().invoke({'raw': '  The   quick brown\nFox  '}))


if __name__ == '__main__':
    main()
