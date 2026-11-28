"""Day 1, exercise 1: the quest board. (Reference solution)

The board at the town square remembers which quests each adventurer has
taken. Each adventurer is a thread.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class BoardState(TypedDict):
    quest: str  # the quest being taken now
    quests: Annotated[list[str], operator.add]  # every quest taken so far


def pin_quest(state: BoardState) -> dict:
    """Done for you. Add the new quest to the list."""
    return {'quests': [state['quest']]}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """START -> pin_quest -> END, compiled with the checkpointer."""
    builder = StateGraph(BoardState)
    builder.add_node(pin_quest)
    builder.add_edge(START, 'pin_quest')
    builder.add_edge('pin_quest', END)
    return builder.compile(checkpointer=checkpointer)


def take_quest(graph: CompiledStateGraph, adventurer: str, quest: str) -> list[str]:
    """Run the graph with the quest, on the adventurer's own thread (use
    their name as the thread_id). Return every quest they've taken."""
    config = {'configurable': {'thread_id': adventurer}}
    result = graph.invoke({'quest': quest}, config)
    return result['quests']


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    print('Tam: ', take_quest(graph, 'tam', 'Find the lost cat'))
    print('Mara:', take_quest(graph, 'mara', 'Guard the bridge'))
    print('Tam: ', take_quest(graph, 'tam', 'Clear the cellar of rats'))
