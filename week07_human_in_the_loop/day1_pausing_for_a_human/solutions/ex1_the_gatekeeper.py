"""Day 1, exercise 1: the gatekeeper. (Reference solution)

The gatekeeper of Lanternfell asks every visitor's name before opening
the gate. The graph pauses at the question, and carries on with the name.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

QUESTION = 'Who goes there?'


class GateState(TypedDict):
    visitor: str
    greeting: str


def ask_name(state: GateState) -> dict:
    """Pause the graph with interrupt(QUESTION). When it carries on,
    interrupt() returns the answer: return it as the visitor."""
    name = interrupt(QUESTION)
    return {'visitor': name}


def open_gate(state: GateState) -> dict:
    """Done for you."""
    return {'greeting': f'The gate creaks open. Welcome to Lanternfell, {state['visitor']}.'}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> ask_name -> open_gate -> END."""
    builder = StateGraph(GateState)
    builder.add_node(ask_name)
    builder.add_node(open_gate)
    builder.add_edge(START, 'ask_name')
    builder.add_edge('ask_name', 'open_gate')
    builder.add_edge('open_gate', END)
    return builder.compile(checkpointer=checkpointer)


def arrive(graph: CompiledStateGraph, config: dict) -> str:
    """Start a run with {'visitor': '', 'greeting': ''} on the config's
    thread. It stops at the question: return the question, which is the
    value of the first interrupt in the result's '__interrupt__' list."""
    result = graph.invoke({'visitor': '', 'greeting': ''}, config)
    return result['__interrupt__'][0].value


def give_name(graph: CompiledStateGraph, config: dict, name: str) -> str:
    """Carry on the paused run on the config's thread, with the name as
    the answer: invoke Command(resume=name). Return the greeting."""
    result = graph.invoke(Command(resume=name), config)
    return result['greeting']


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'visitor-1'}}
    print('Gatekeeper:', arrive(graph, config))
    name = input('You say:    ').strip() or 'a stranger'
    print(give_name(graph, config, name))
