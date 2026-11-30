"""Day 1, exercise 2: the town crier.

The town hall writes the day's news, and the town crier, a subgraph,
rings his bell and shouts it in the square. Both add lines to the same
list of news, with a reducer that adds new lines on the end. Run this
file before you change anything: every line written before the crier
comes out twice. Your job is to fix it.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class NewsState(TypedDict):
    news: Annotated[list[str], operator.add]
    town: str


class CrierInput(TypedDict):
    """The keys the crier takes in. It only needs the town's name.

    Give it one key, town, a str. Then the crier's news starts empty, so
    it hands back only the lines it adds."""

    # TODO: add the town key here


def ring_bell(state: NewsState) -> dict:
    """Done for you."""
    return {'news': ['Ding! Ding! Ding!']}


def shout(state: NewsState) -> dict:
    """Done for you."""
    return {'news': [f'Hear ye, people of {state["town"]}! The news is read.']}


def build_crier() -> CompiledStateGraph:
    """Build and compile the crier: START -> ring_bell -> shout -> END.

    It uses NewsState, so it shares the news with the town hall. Pass
    input_schema=CrierInput to StateGraph(), so it only takes in what's
    in CrierInput."""

    # TODO: pass input_schema=CrierInput
    builder = StateGraph(NewsState)
    builder.add_node(ring_bell)
    builder.add_node(shout)
    builder.add_edge(START, 'ring_bell')
    builder.add_edge('ring_bell', 'shout')
    builder.add_edge('shout', END)
    return builder.compile()


def write_news(state: NewsState) -> dict:
    """Done for you."""
    return {'news': ['The mill is turning again.', 'The ferry runs at dawn tomorrow.']}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> write_news -> crier -> END"""
    builder = StateGraph(NewsState)
    builder.add_node(write_news)
    builder.add_node('crier', build_crier())
    builder.add_edge(START, 'write_news')
    builder.add_edge('write_news', 'crier')
    builder.add_edge('crier', END)
    return builder.compile()


def main() -> None:
    result = build_graph().invoke({'news': ['Good morning.'], 'town': 'Lanternfell'})
    for line in result['news']:
        print(line)


if __name__ == '__main__':
    main()
