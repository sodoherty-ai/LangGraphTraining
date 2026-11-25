"""Day 2 demo: writing your own reducers.

Run it from this day's folder:
    uv run demos/custom_reducers.py

The reducers come first, then the state and the nodes, each under a
'# Section N' comment. The block at the bottom runs each section in
order, under the same comments.
"""

from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


# Section 1: a reducer is a plain function: (current value, update) -> new value.
def keep_highest(current: int, update: int) -> int:
    return max(current, update)


# Section 2: merge two dicts into a NEW dict. Keys in the update win.
def merge_dicts(current: dict, update: dict) -> dict:
    return {**current, **update}


class GameState(TypedDict, total=False):
    best_score: Annotated[int, keep_highest]
    settings: Annotated[dict[str, str], merge_dicts]


def run(label: str, *nodes, start: dict) -> None:
    """Build a NEW straight-line graph on GameState from the given nodes,
    run it, and print the result after the label. The same helper as
    day 1's demo, always using GameState."""
    builder = StateGraph(GameState)
    builder.add_sequence(list(nodes))
    builder.add_edge(START, nodes[0].__name__)
    builder.add_edge(nodes[-1].__name__, END)
    result = builder.compile().invoke(start)
    print(f'{label}:', result)


# Section 1: three rounds, three scores. Only the best is kept.
def round_one(state: GameState) -> dict:
    return {'best_score': 40}


def round_two(state: GameState) -> dict:
    return {'best_score': 75}


def round_three(state: GameState) -> dict:
    return {'best_score': 60}


# Section 2: each node sets one setting, and the others are kept.
def turn_music_off(state: GameState) -> dict:
    return {'settings': {'music': 'off'}}


def pick_hard_mode(state: GameState) -> dict:
    return {'settings': {'difficulty': 'hard'}}


if __name__ == '__main__':
    # Section 1: 40, then 75, then 60. The best is 75.
    run('Section 1', round_one, round_two, round_three, start={})

    # Section 2: music and difficulty are both set, and volume is kept.
    run('Section 2', turn_music_off, pick_hard_mode, start={'settings': {'volume': 'loud'}})
