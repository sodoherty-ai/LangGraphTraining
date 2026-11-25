"""The hero creator. Hollowmere v0.1 (week 1 capstone).

Follow week01_graphs_without_llm/day5_capstone/README.md step by step.
You'll end up with this graph:

    START -> roll_stats -> apply_class_bonus -> work_out_hp_and_gold
          -> choose_title -> write_sheet -> END
"""

import random
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

HeroClass = Literal["warrior", "mage", "rogue"]

STAT_NAMES = ["strength", "agility", "wits"]
CLASS_BONUS = {"warrior": "strength", "rogue": "agility", "mage": "wits"}
TITLES = {"strength": "the Strong", "agility": "the Swift", "wits": "the Clever"}


class HeroState(TypedDict, total=False):
    # Supplied by the caller
    name: str
    hero_class: HeroClass
    seed: int
    # Filled in by the nodes
    stats: dict[str, int]
    hp: int
    gold: int
    title: str
    sheet: str


def roll_stats(state: HeroState) -> dict:
    # TODO (step 1)
    raise NotImplementedError


def apply_class_bonus(state: HeroState) -> dict:
    # TODO (step 2)
    raise NotImplementedError


def work_out_hp_and_gold(state: HeroState) -> dict:
    # TODO (step 3)
    raise NotImplementedError


def choose_title(state: HeroState) -> dict:
    # TODO (step 4)
    raise NotImplementedError


def write_sheet(state: HeroState) -> dict:
    # TODO (step 5)
    raise NotImplementedError


def build_graph() -> CompiledStateGraph:
    # TODO (step 6)
    raise NotImplementedError


def create_hero(name: str, hero_class: HeroClass, seed: int | None = None) -> HeroState:
    # TODO (step 7)
    raise NotImplementedError
