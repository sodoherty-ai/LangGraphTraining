"""Day 3, exercise 1: a three-step text pipeline. (Reference solution)"""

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
    text = re.sub(r'\s+', ' ', state['raw']).strip().lower()
    return {'clean': text}


def count(state: TextState) -> dict:
    words = state['clean'].split()
    return {
        'word_count': len(words),
        'char_count': len(state['clean']),
        # max() keeps the first one it sees on a tie, which is what we want.
        'longest_word': max(words, key=len) if words else '',
    }


def summarise(state: TextState) -> dict:
    return {
        'summary': (
            f'{state['word_count']} words, {state['char_count']} characters, '
            f'longest word: {state['longest_word'] or '-'}'
        )
    }


def build_graph() -> CompiledStateGraph:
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
