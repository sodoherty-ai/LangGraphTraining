"""Day 2 demo: the royal decree.

Run it from this day's folder. It doesn't need .env:
    uv run demos/royal_decree.py

The scribe writes a decree, and the queen must approve it, edit it or
reject it before it's read out in the square. Nothing is proclaimed
until she has said so. The numbered comments match the lesson.
"""

from typing import Literal, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt


class DecreeState(TypedDict):
    topic: str
    draft: str
    outcome: str


def write_decree(state: DecreeState) -> dict:
    return {'draft': f'By order of the queen, {state['topic']}.'}


def review(state: DecreeState) -> Command[Literal['proclaim', 'tear_up']]:
    # 1. Show the reviewer what is about to happen, and what they can do.
    decision = interrupt(
        {
            'question': 'Shall this decree be proclaimed?',
            'draft': state['draft'],
            'actions': ['approve', 'edit', 'reject'],
        }
    )

    # 2. The answer is a dict too. Its 'action' says what to do.
    # 3. A Command chooses the next node, as in week 3.
    if decision['action'] == 'approve':
        return Command(goto='proclaim')

    if decision['action'] == 'edit':
        # 4. An edit replaces the draft with the reviewer's own words.
        return Command(update={'draft': decision['text']}, goto='proclaim')

    return Command(update={'outcome': f'Torn up: {decision['reason']}'}, goto='tear_up')


# 5. The action happens after the review, so it only ever runs once approved.
def proclaim(state: DecreeState) -> dict:
    return {'outcome': f'Read out in the square: {state['draft']}'}


def tear_up(state: DecreeState) -> dict:
    return {}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    builder = StateGraph(DecreeState)
    builder.add_node(write_decree)
    builder.add_node(review)
    builder.add_node(proclaim)
    builder.add_node(tear_up)
    builder.add_edge(START, 'write_decree')
    builder.add_edge('write_decree', 'review')

    # review returns a Command, so it has no edges out of it.
    builder.add_edge('proclaim', END)
    builder.add_edge('tear_up', END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    decisions = {
        'taxes': {'action': 'approve'},
        'feast': {'action': 'edit', 'text': 'By order of the queen, a feast for everyone.'},
        'dragons': {'action': 'reject', 'reason': 'we have no dragons'},
    }
    topics = {
        'taxes': 'taxes are due on the first of the month',
        'feast': 'there shall be a feast for the nobles',
        'dragons': 'all dragons must be kept on a lead',
    }
    for name, decision in decisions.items():
        config = {'configurable': {'thread_id': name}}
        result = graph.invoke({'topic': topics[name], 'draft': '', 'outcome': ''}, config)
        print('The queen reads:', result['__interrupt__'][0].value['draft'])
        print('She says:       ', decision)
        result = graph.invoke(Command(resume=decision), config)
        print(result['outcome'])
        print()
