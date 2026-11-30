"""Day 3 demo: the toll bridge.

Run it from this day's folder:
    uv run demos/the_toll_bridge.py

A troll guards the bridge over the Hollow river. The toll is a subgraph:
count your coins, ask whether you'll pay, take the toll. The question is
an interrupt() inside the subgraph, and it pauses the whole trip until
you answer. The numbered comments match the lesson.
"""

from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

TOLL = 3


class TollState(TypedDict):
    coins: int
    toll: int
    paid: bool


def count_coins(state: TollState) -> dict:
    print(f'  toll: count_coins: you have {state["coins"]} coins')
    return {'toll': TOLL}


def ask_toll(state: TollState) -> dict:
    # 2. The question pauses the whole run, parent and all.
    answer = interrupt({'question': f'The troll wants {state["toll"]} coins. Pay? (yes/no)'})
    return {'paid': answer.strip().lower() == 'yes'}


def take_toll(state: TollState) -> dict:
    if state['paid'] and state['coins'] >= state['toll']:
        print(f'  toll: take_toll: the troll takes {state["toll"]} coins')
        return {'coins': state['coins'] - state['toll']}

    print('  toll: take_toll: the troll blocks the way')
    return {'paid': False}


def build_toll() -> CompiledStateGraph:
    builder = StateGraph(TollState)
    builder.add_node(count_coins)
    builder.add_node(ask_toll)
    builder.add_node(take_toll)
    builder.add_edge(START, 'count_coins')
    builder.add_edge('count_coins', 'ask_toll')
    builder.add_edge('ask_toll', 'take_toll')
    builder.add_edge('take_toll', END)

    # 1. No checkpointer here: the subgraph uses its parent's.
    return builder.compile()


class TripState(TypedDict):
    coins: int
    paid: bool
    bank: str


def arrive(state: TripState) -> dict:
    print('arrive: you reach the bridge over the Hollow river')
    return {'bank': 'the near bank'}


def cross(state: TripState) -> dict:
    if state['paid']:
        print(f'cross: you cross to the far bank, with {state["coins"]} coins left')
        return {'bank': 'the far bank'}

    print('cross: you stay on the near bank')
    return {}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    builder = StateGraph(TripState)
    builder.add_node(arrive)
    builder.add_node('toll', build_toll())
    builder.add_node(cross)
    builder.add_edge(START, 'arrive')
    builder.add_edge('arrive', 'toll')
    builder.add_edge('toll', 'cross')
    builder.add_edge('cross', END)

    # 1. Only the parent gets a checkpointer.
    return builder.compile(checkpointer=checkpointer)


def main() -> None:
    graph = build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'trip'}}
    result = graph.invoke({'coins': 5}, config)
    while '__interrupt__' in result:
        # 3. subgraphs=True shows the paused subgraph's own state.
        inside = graph.get_state(config, subgraphs=True).tasks[0].state
        print(f'  (paused inside the toll, before {inside.next[0]}, toll {inside.values["toll"]})')

        # 4. Answer the parent, as in week 7. The subgraph carries on from
        #    its question: count_coins doesn't run again.
        question = result['__interrupt__'][0].value['question']
        result = graph.invoke(Command(resume=input(f'{question} ')), config)

    print(f'\nYou end up on {result["bank"]}, with {result["coins"]} coins.')


if __name__ == '__main__':
    main()
