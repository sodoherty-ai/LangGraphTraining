"""Day 3, exercise 2: the parrot. (Reference solution)

The pet shop's parrot repeats every word a customer teaches it, and it
never forgets. The parrot is a subgraph, called from a node, with a
state of its own. Each customer is a thread, and the parrot remembers
each customer's words separately, from one visit to the next. Your code
builds the parrot so it remembers, and the node that visits it.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

MAX_WORDS = 3


class ParrotState(TypedDict):
    word: str  # the word taught on this visit
    heard: Annotated[list[str], operator.add]  # every word so far
    noise: str


def hear(state: ParrotState) -> dict:
    """Done for you."""
    return {'heard': [state['word']]}


def squawk(state: ParrotState) -> dict:
    """Done for you. Repeat every word heard so far."""
    return {'noise': ' '.join(f'{word.upper()}!' for word in state['heard'])}


def build_parrot() -> CompiledStateGraph:
    """Build the parrot: START -> hear -> squawk -> END, with ParrotState.

    Compile it with checkpointer=True, so it keeps its state from one
    visit to the next, for each customer."""
    builder = StateGraph(ParrotState)
    builder.add_node(hear)
    builder.add_node(squawk)
    builder.add_edge(START, 'hear')
    builder.add_edge('hear', 'squawk')
    builder.add_edge('squawk', END)
    return builder.compile(checkpointer=True)


class ShopState(TypedDict):
    word: str
    reply: str


def visit_parrot(state: ShopState) -> dict:
    """A node. Teach the parrot the customer's word.

    Invoke build_parrot() with {'word': ...}, the word from the state,
    and return {'reply': ...} with the parrot's noise."""
    result = build_parrot().invoke({'word': state['word']})
    return {'reply': result['noise']}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> visit_parrot -> END, with the checkpointer."""
    builder = StateGraph(ShopState)
    builder.add_node(visit_parrot)
    builder.add_edge(START, 'visit_parrot')
    builder.add_edge('visit_parrot', END)
    return builder.compile(checkpointer=checkpointer)


def main() -> None:
    graph = build_graph(InMemorySaver())
    customer = input('What is your name? ').strip().lower() or 'nobody'
    config = {'configurable': {'thread_id': customer}}
    for visit in range(MAX_WORDS):
        word = input('Teach the parrot a word: ').strip()
        if not word:
            break

        print(f'  The parrot: {graph.invoke({"word": word}, config)["reply"]}')


if __name__ == '__main__':
    main()
