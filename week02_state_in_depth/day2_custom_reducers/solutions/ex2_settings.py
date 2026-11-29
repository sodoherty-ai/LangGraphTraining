"""Day 2, exercise 2: game settings. (Reference solution)

Each node changes one or two settings. Write a reducer that merges the
changes into the settings, and removes a setting when its new value is None.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


def merge_settings(current: dict[str, str], update: dict[str, str | None]) -> dict[str, str]:
    """Return a NEW dict with the settings from `current`, changed by `update`.

    For each key in `update`:
      - if its value is None, remove that key (if it's there)
      - otherwise, set the key to the new value

        merge_settings({'music': 'on', 'volume': 'loud'}, {'music': None, 'difficulty': 'hard'})
            -> {'volume': 'loud', 'difficulty': 'hard'}

    Don't change `current`. Start from a copy: dict(current).
    """
    settings = dict(current)
    for key, value in update.items():
        if value is None:
            settings.pop(key, None)
        else:
            settings[key] = value

    return settings


class GameState(TypedDict, total=False):
    settings: Annotated[dict[str, str], merge_settings]


def pick_hard_mode(state: GameState) -> dict:
    return {'settings': {'difficulty': 'hard'}}


def mute(state: GameState) -> dict:
    return {'settings': {'music': None, 'sound': 'quiet'}}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(GameState)
    builder.add_sequence([pick_hard_mode, mute])
    builder.add_edge(START, 'pick_hard_mode')
    builder.add_edge('mute', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'settings': {'music': 'on', 'volume': 'loud'}}))
