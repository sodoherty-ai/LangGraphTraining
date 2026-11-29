"""Day 3 demo: doors and dice.

Run it from this day's folder. It doesn't need .env:
    uv run demos/doors_and_dice.py

The first graph keeps asking until it gets a door that exists. The other
two roll a dice and ask if you'll keep it: one rolls again every time it
resumes, and one doesn't. The numbered comments match the lesson.
"""

import random
from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

DOORS = ['1', '2', '3']
MAX_ATTEMPTS = 3
FALLBACK_DOOR = '1'


class DoorState(TypedDict):
    door: str


class DiceState(TypedDict):
    roll: int
    kept: str


# ---------- Part 1: asking until it makes sense ----------


def choose_door(state: DoorState) -> dict:
    print('  (choose_door starts)')
    question = 'Pick a door: 1, 2 or 3.'

    # 1. Keep asking until the answer is one you can use, up to a limit.
    for attempt in range(MAX_ATTEMPTS):
        answer = interrupt(question)
        if answer in DOORS:
            return {'door': answer}

        question = f'There is no door {answer!r}. Pick 1, 2 or 3.'

    # Out of attempts: stop asking, and fall back to a safe choice.
    print(f'  (no good answer after {MAX_ATTEMPTS} tries, so door {FALLBACK_DOOR})')
    return {'door': FALLBACK_DOOR}


def build_door_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    builder = StateGraph(DoorState)
    builder.add_node(choose_door)
    builder.add_edge(START, 'choose_door')
    builder.add_edge('choose_door', END)
    return builder.compile(checkpointer=checkpointer)


# ---------- Part 2: code before an interrupt runs again ----------


def roll_and_ask(state: DiceState) -> dict:
    # 3. This line runs again on every resume, so the dice is rolled again.
    roll = random.randint(1, 6)
    print(f'  (rolling... {roll})')
    answer = interrupt(f'You rolled a {roll}. Keep it?')
    return {'roll': roll, 'kept': answer}


def roll(state: DiceState) -> dict:
    roll = random.randint(1, 6)
    print(f'  (rolling... {roll})')
    return {'roll': roll}


def ask_to_keep(state: DiceState) -> dict:
    # 4. The roll was saved by the node before, so it can't change.
    answer = interrupt(f'You rolled a {state['roll']}. Keep it?')
    return {'kept': answer}


def build_dice_graph(checkpointer: BaseCheckpointSaver, careful: bool) -> CompiledStateGraph:
    builder = StateGraph(DiceState)
    if careful:
        builder.add_node(roll)
        builder.add_node(ask_to_keep)
        builder.add_edge(START, 'roll')
        builder.add_edge('roll', 'ask_to_keep')
        builder.add_edge('ask_to_keep', END)
    else:
        builder.add_node(roll_and_ask)
        builder.add_edge(START, 'roll_and_ask')
        builder.add_edge('roll_and_ask', END)

    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    # 1. A wrong answer gets another question, until one makes sense.
    # 2. The node starts again on every resume. The answers it already
    #    had come back in the same order, without stopping.
    print('Part 1: the doors')
    graph = build_door_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'doors'}}
    result = graph.invoke({'door': ''}, config)
    for answer in ['blue', '7', '2']:
        print('Asked:', result['__interrupt__'][0].value, '| You say:', answer)
        result = graph.invoke(Command(resume=answer), config)
    print('You open door', result['door'])

    # The limit: three wrong answers, and the node stops asking.
    print('\nPart 1b: too many wrong answers')
    config = {'configurable': {'thread_id': 'stubborn'}}
    result = graph.invoke({'door': ''}, config)
    for answer in ['blue', 'red', 'green']:
        print('Asked:', result['__interrupt__'][0].value, '| You say:', answer)
        result = graph.invoke(Command(resume=answer), config)
    print('You open door', result['door'])

    # 3. Rolling before the interrupt: the dice is rolled again on resume.
    print('\nPart 2: roll and ask in one node')
    graph = build_dice_graph(InMemorySaver(), careful=False)
    config = {'configurable': {'thread_id': 'dice'}}
    result = graph.invoke({'roll': 0, 'kept': ''}, config)
    print('Asked:', result['__interrupt__'][0].value)
    result = graph.invoke(Command(resume='yes'), config)
    print('You kept a', result['roll'])

    # 4. Rolling in a node of its own: the saved roll is used on resume.
    print('\nPart 3: roll in its own node')
    graph = build_dice_graph(InMemorySaver(), careful=True)
    result = graph.invoke({'roll': 0, 'kept': ''}, config)
    print('Asked:', result['__interrupt__'][0].value)
    result = graph.invoke(Command(resume='yes'), config)
    print('You kept a', result['roll'])
