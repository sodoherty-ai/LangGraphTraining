"""Day 3, exercise 1: the ferry. (Reference solution)

The ferry over the Hollow river is a subgraph: the ferryman names his
fare, asks if you'll pay, and rows you across. His question is an
interrupt() inside the subgraph, so it pauses the whole journey. Your
code asks the question, and peeks inside the paused ferry to see the fare.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

FARE = 2
LATE_FARE = 4  # after dusk


class FerryState(TypedDict):
    coins: int
    late: bool
    fare: int
    paid: bool


def name_fare(state: FerryState) -> dict:
    """Done for you."""
    return {'fare': LATE_FARE if state['late'] else FARE}


def ask_fare(state: FerryState) -> dict:
    """A node. Ask the traveller if they'll pay.

    Pause with interrupt(), with this question as its value:
        f'The ferryman wants {fare} coins. Pay? (yes/no)'
    using the fare from the state. The answer is what the traveller
    typed. Return {'paid': True} if it's 'yes' (ignoring case and spaces
    at either end), and {'paid': False} if not."""
    answer = interrupt(f'The ferryman wants {state["fare"]} coins. Pay? (yes/no)')
    return {'paid': answer.strip().lower() == 'yes'}


def row_across(state: FerryState) -> dict:
    """Done for you. Take the fare, if it was paid and the coins are there."""
    if state['paid'] and state['coins'] >= state['fare']:
        return {'coins': state['coins'] - state['fare']}

    return {'paid': False}


def build_ferry() -> CompiledStateGraph:
    """Done for you. START -> name_fare -> ask_fare -> row_across -> END"""
    builder = StateGraph(FerryState)
    builder.add_node(name_fare)
    builder.add_node(ask_fare)
    builder.add_node(row_across)
    builder.add_edge(START, 'name_fare')
    builder.add_edge('name_fare', 'ask_fare')
    builder.add_edge('ask_fare', 'row_across')
    builder.add_edge('row_across', END)
    return builder.compile()


class JourneyState(TypedDict):
    coins: int
    late: bool
    paid: bool


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> ferry -> END, with the ferry as a subgraph,
    and the checkpointer on the parent."""
    builder = StateGraph(JourneyState)
    builder.add_node('ferry', build_ferry())
    builder.add_edge(START, 'ferry')
    builder.add_edge('ferry', END)
    return builder.compile(checkpointer=checkpointer)


def waiting_fare(graph: CompiledStateGraph, config: dict) -> int | None:
    """While the journey is paused on the ferryman's question, return the
    fare he named. Return None if nothing is paused.

    1. Get the state with graph.get_state(config, subgraphs=True).
    2. If its .tasks is empty, nothing is paused: return None.
    3. Otherwise .tasks[0].state is the ferry's own state snapshot.
       Return the 'fare' in its .values."""
    snapshot = graph.get_state(config, subgraphs=True)
    if not snapshot.tasks:
        return None

    return snapshot.tasks[0].state.values['fare']


def main() -> None:
    graph = build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'journey'}}
    late = input('Is it after dusk? (yes/no) ').strip().lower() == 'yes'
    result = graph.invoke({'coins': 6, 'late': late}, config)
    while '__interrupt__' in result:
        print(f'  (the ferry is paused, with a fare of {waiting_fare(graph, config)})')
        answer = input(f'{result["__interrupt__"][0].value} ')
        result = graph.invoke(Command(resume=answer), config)

    if result['paid']:
        print(f'You cross the river, with {result["coins"]} coins left.')
    else:
        print('You stay on this side of the river.')


if __name__ == '__main__':
    main()
