"""Day 2 demo: a loop.

Run it from this day's folder:
    uv run demos/guessing_game.py

The graph guesses a secret number from 1 to 100. Each time round the
loop it guesses the middle of what's left, and hears 'higher' or
'lower'. The numbered comments match the lesson.
"""

import operator
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class GuessState(TypedDict, total=False):
    secret: int
    low: int
    high: int
    guesses: Annotated[list[int], operator.add]


# 1. The node that runs each time round the loop.
def guess(state: GuessState) -> dict:
    middle = (state['low'] + state['high']) // 2
    if middle < state['secret']:
        return {'guesses': [middle], 'low': middle + 1}

    if middle > state['secret']:
        return {'guesses': [middle], 'high': middle - 1}

    return {'guesses': [middle]}


# 2. The router decides: go round again, or stop.
def route_guess(state: GuessState) -> Literal['guess', '__end__']:
    if state['guesses'][-1] == state['secret']:
        return END

    return 'guess'


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(GuessState)
    builder.add_node(guess)
    builder.add_edge(START, 'guess')

    # 3. The router can send the graph BACK to guess. That makes the loop.
    builder.add_conditional_edges('guess', route_guess)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()

    # 4. Seven guesses at most, for any number from 1 to 100.
    result = graph.invoke({'secret': 37, 'low': 1, 'high': 100})
    print('Guesses:', result['guesses'])

    # 5. Streaming shows the loop going round, one step at a time.
    for step, update in enumerate(graph.stream({'secret': 90, 'low': 1, 'high': 100}), start=1):
        print(f'Step {step}:', update)

    # 6. The drawing shows the loop: a dotted line from guess back to itself.
    mermaid = graph.get_graph().draw_mermaid()
    out = Path(__file__).with_name('guessing_graph.md')
    out.write_text(f'# The guessing game\n\n```mermaid\n{mermaid}```\n')
    print(f'Saved the drawing to {out.name}')
