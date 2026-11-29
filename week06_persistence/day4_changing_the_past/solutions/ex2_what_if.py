"""Day 4, exercise 2: what if? (Reference solution)

A troll guards the bridge, and asks a riddle. Our hero guessed wrong.
Fork the story from just before the answer, with a different guess, and
see what would have happened.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

RIDDLE = 'What has roots nobody sees, and is taller than trees?'
SOLUTION = 'a mountain'


class BridgeState(TypedDict):
    guess: str
    riddle: str
    crossed: bool


def ask_riddle(state: BridgeState) -> dict:
    return {'riddle': RIDDLE}


def judge(state: BridgeState) -> dict:
    return {'crossed': state['guess'].strip().lower() == SOLUTION}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> ask_riddle -> judge -> END."""
    builder = StateGraph(BridgeState)
    builder.add_node(ask_riddle)
    builder.add_node(judge)
    builder.add_edge(START, 'ask_riddle')
    builder.add_edge('ask_riddle', 'judge')
    builder.add_edge('judge', END)
    return builder.compile(checkpointer=InMemorySaver())


def what_if(graph: CompiledStateGraph, config: dict, node: str, changes: dict) -> dict:
    """Fork the story from the newest save whose next node is node, with
    the changes, and return the final state of the new branch.

    1. Find the snapshot in graph.get_state_history(config) whose .next is
       (node,).
    2. graph.update_state(snapshot.config, changes) makes the fork, and
       returns its config.
    3. Invoke the graph with None and the fork's config."""
    for snapshot in graph.get_state_history(config):
        if snapshot.next == (node,):
            fork = graph.update_state(snapshot.config, changes)
            return graph.invoke(None, fork)

    raise ValueError(f'No save is waiting to run {node}.')


if __name__ == '__main__':
    graph = build_graph()
    config = {'configurable': {'thread_id': 'bridge'}}
    result = graph.invoke({'guess': 'a tree'}, config)
    print("'a tree'     crossed:", result['crossed'])
    result = what_if(graph, config, 'judge', {'guess': 'a mountain'})
    print("'a mountain' crossed:", result['crossed'])
