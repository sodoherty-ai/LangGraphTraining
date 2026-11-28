"""Day 2, exercise 2: the guest book. (Reference solution)

The inn's guest book lists everyone who has ever stayed, and a guest can
ask to be forgotten. Both work on the checkpointer itself, not the graph.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class StayState(TypedDict):
    nights: Annotated[int, operator.add]


def stay(state: StayState) -> dict:
    """Done for you. Nothing else to do: the reducer adds the nights."""
    return {}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(StayState)
    builder.add_node(stay)
    builder.add_edge(START, 'stay')
    builder.add_edge('stay', END)
    return builder.compile(checkpointer=checkpointer)


def guests(checkpointer: BaseCheckpointSaver) -> list[str]:
    """Return the name of every guest who has a thread, sorted, each once.

    checkpointer.list(None) gives every save from every thread. Each save
    has a .config, and its thread id is in config['configurable']['thread_id'].
    A guest has many saves, so collect the names in a set first."""
    names = {save.config['configurable']['thread_id'] for save in checkpointer.list(None)}
    return sorted(names)


def forget(checkpointer: BaseCheckpointSaver, guest: str) -> None:
    """Delete every save on the guest's thread, with
    checkpointer.delete_thread(thread_id)."""
    checkpointer.delete_thread(guest)


if __name__ == '__main__':
    checkpointer = InMemorySaver()
    graph = build_graph(checkpointer)
    for guest, nights in [('tam', 2), ('mara', 1), ('tam', 1), ('bram', 3)]:
        graph.invoke({'nights': nights}, {'configurable': {'thread_id': guest}})
    print('Guests:', guests(checkpointer))
    forget(checkpointer, 'bram')
    print('After forgetting Bram:', guests(checkpointer))
