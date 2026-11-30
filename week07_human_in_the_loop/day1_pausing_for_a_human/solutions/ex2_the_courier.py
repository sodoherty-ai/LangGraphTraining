"""Day 1, exercise 2: the courier. (Reference solution)

The courier brings parcels around Lanternfell, and each one waits for a
signature. Each customer is a thread. Find out who is still waiting,
and sign for them all.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt


class ParcelState(TypedDict):
    parcel: str
    signed_by: str


def get_signature(state: ParcelState) -> dict:
    """Done for you. Wait for someone to sign for the parcel."""
    signature = interrupt(f'Sign here for your {state['parcel']}, please.')
    return {'signed_by': signature}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. START -> get_signature -> END."""
    builder = StateGraph(ParcelState)
    builder.add_node(get_signature)
    builder.add_edge(START, 'get_signature')
    builder.add_edge('get_signature', END)
    return builder.compile(checkpointer=checkpointer)


def deliver(graph: CompiledStateGraph, customer: str, parcel: str) -> None:
    """Done for you. Start a delivery on the customer's thread."""
    config = {'configurable': {'thread_id': customer}}
    graph.invoke({'parcel': parcel, 'signed_by': ''}, config)


def waiting_for(graph: CompiledStateGraph, customer: str) -> str | None:
    """Return the question the customer's thread is waiting on, or None if
    it isn't waiting. Read it with get_state(): the snapshot's .interrupts
    is a tuple of the interrupts it's waiting on, empty if there are none.
    Don't invoke the graph."""
    snapshot = graph.get_state({'configurable': {'thread_id': customer}})
    if not snapshot.interrupts:
        return None

    return snapshot.interrupts[0].value


def sign_all(graph: CompiledStateGraph, customers: list[str], signature: str) -> list[str]:
    """Sign for every customer whose thread is waiting, by resuming it with
    Command(resume=signature). Skip the ones that aren't waiting. Return
    the customers you signed for, in the same order."""
    signed = []
    for customer in customers:
        if waiting_for(graph, customer) is None:
            continue

        config = {'configurable': {'thread_id': customer}}
        graph.invoke(Command(resume=signature), config)
        signed.append(customer)

    return signed


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    deliver(graph, 'mara', 'new boots')
    deliver(graph, 'tam', 'map of the marsh')
    for customer in ['mara', 'tam', 'bram']:
        print(f'{customer}: {waiting_for(graph, customer)}')
    print('Signed for:', sign_all(graph, ['mara', 'tam', 'bram'], 'the innkeeper'))
    print('mara:', waiting_for(graph, 'mara'))
