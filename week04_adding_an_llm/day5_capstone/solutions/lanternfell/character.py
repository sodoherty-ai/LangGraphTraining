"""The hero creator. Lanternfell v0.1 (week 1 capstone, reference solution).

Each function says which step it is and what to do. The README in
week01_graphs_without_llm/day5_capstone/ explains every step in more detail.
You'll end up with this graph:

    START -> roll_stats -> apply_class_bonus -> work_out_hp_and_gold
          -> choose_title -> write_sheet -> END
"""

import random
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

HeroClass = Literal['warrior', 'mage', 'rogue']

STAT_NAMES = ['strength', 'agility', 'wits']
CLASS_BONUS = {'warrior': 'strength', 'rogue': 'agility', 'mage': 'wits'}
TITLES = {'strength': 'the Strong', 'agility': 'the Swift', 'wits': 'the Clever'}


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
    """Step 1. Roll strength, agility and wits, in that order.

    Each stat is the total of three six-sided dice. Make ONE set of dice with
    dice = random.Random(state['seed']) and use dice.randint(1, 6) for all
    nine rolls. Looping over STAT_NAMES gives you the right order.

    Return {'stats': {'strength': ..., 'agility': ..., 'wits': ...}}.
    """
    dice = random.Random(state['seed'])
    stats = {}
    for stat in STAT_NAMES:
        stats[stat] = dice.randint(1, 6) + dice.randint(1, 6) + dice.randint(1, 6)

    return {'stats': stats}


def apply_class_bonus(state: HeroState) -> dict:
    """Step 2. Add 2 to the stat in CLASS_BONUS for the hero's class.

    Return all three stats, not just the changed one: the new dict
    replaces the old one. Copy first with dict(state['stats']) and change
    the copy. Don't change state['stats'] itself.
    """
    boosted = dict(state['stats'])  # a copy, so we never change the old dict
    boosted[CLASS_BONUS[state['hero_class']]] += 2
    return {'stats': boosted}


def work_out_hp_and_gold(state: HeroState) -> dict:
    """Step 3. Work out hp and gold from the stats (bonus included).

    hp   = 10 + strength, plus 5 more for a warrior
    gold = 10 + 2 * wits

    Return both in one dict: {'hp': ..., 'gold': ...}.
    """
    stats = state['stats']
    hp = 10 + stats['strength']
    if state['hero_class'] == 'warrior':
        hp += 5

    return {'hp': hp, 'gold': 10 + 2 * stats['wits']}


def choose_title(state: HeroState) -> dict:
    """Step 4. Pick the title for the hero's best stat, using TITLES.

    On a tie, the first stat in STAT_NAMES order wins.
    Return {'title': ...}, for example {'title': 'the Clever'}.
    """
    stats = state['stats']

    # max() returns the first stat with the top score, so ties go to
    # strength, then agility, then wits, which is the order of STAT_NAMES.
    best = max(STAT_NAMES, key=lambda stat: stats[stat])
    return {'title': TITLES[best]}


def write_sheet(state: HeroState) -> dict:
    """Step 5. Build the character sheet as one string.

    It must look exactly like this, lines joined with '\n' and no newline
    at the end. The labels are padded with spaces so the values line up,
    and 'mage'.capitalize() gives 'Mage':

        === Ada the Clever ===
        Class:    Mage
        Strength: 8
        Agility:  11
        Wits:     17
        HP:       18
        Gold:     44

    Return {'sheet': ...}.
    """
    stats = state['stats']
    lines = [
        f'=== {state['name']} {state['title']} ===',
        f'Class:    {state['hero_class'].capitalize()}',
        f'Strength: {stats['strength']}',
        f'Agility:  {stats['agility']}',
        f'Wits:     {stats['wits']}',
        f'HP:       {state['hp']}',
        f'Gold:     {state['gold']}',
    ]
    return {'sheet': '\n'.join(lines)}


def build_graph() -> CompiledStateGraph:
    """Step 6. Wire the five nodes in the order shown at the top of this
    file, and return the COMPILED graph. Node names must match the function
    names (add_sequence does that for you)."""
    builder = StateGraph(HeroState)
    builder.add_sequence(
        [roll_stats, apply_class_bonus, work_out_hp_and_gold, choose_title, write_sheet]
    )
    builder.add_edge(START, 'roll_stats')
    builder.add_edge('write_sheet', END)
    return builder.compile()


def create_hero(name: str, hero_class: HeroClass, seed: int | None = None) -> HeroState:
    """Step 7. Run the graph for a new hero and return the final state.

    If seed is None, pick one with random.randrange(1_000_000). Then call
    build_graph().invoke() with name, hero_class and seed.
    """
    if seed is None:
        seed = random.randrange(1_000_000)

    graph = build_graph()
    return graph.invoke({'name': name, 'hero_class': hero_class, 'seed': seed})
