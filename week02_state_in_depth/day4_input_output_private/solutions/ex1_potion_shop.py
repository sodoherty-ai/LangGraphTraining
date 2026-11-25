"""Day 4, exercise 1: the potion shop's public face. (Reference solution)

The potion graph works, but it hands back all of its working-out. Give it
an input schema and an output schema so callers see only what they need.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class PotionState(TypedDict, total=False):
    ingredients: list[str]
    heat: int
    colour: str
    potion: str
    strength: int


class PotionInput(TypedDict):
    """The input schema. A caller passes only `ingredients`, a list of strings."""

    ingredients: list[str]


class PotionOutput(TypedDict):
    """The output schema. invoke() returns only `potion` (a str) and `strength` (an int)."""

    potion: str
    strength: int


def heat_cauldron(state: PotionState) -> dict:
    return {'heat': 10 * len(state['ingredients'])}


def stir(state: PotionState) -> dict:
    return {'colour': 'green' if 'frog' in state['ingredients'] else 'blue'}


def bottle(state: PotionState) -> dict:
    return {'potion': f'{state['colour']} potion', 'strength': state['heat'] // 10}


def build_graph() -> CompiledStateGraph:
    """Pass the two schemas to StateGraph, as well as PotionState.

    When it works, build_graph().invoke({'ingredients': ['frog', 'moss']})
    returns exactly {'potion': 'green potion', 'strength': 2}.
    """
    builder = StateGraph(PotionState, input_schema=PotionInput, output_schema=PotionOutput)
    builder.add_sequence([heat_cauldron, stir, bottle])
    builder.add_edge(START, 'heat_cauldron')
    builder.add_edge('bottle', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'ingredients': ['frog', 'moss']}))
