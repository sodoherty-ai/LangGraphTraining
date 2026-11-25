"""The hero creator. Hollowmere v0.1 (reference solution, end of week 1).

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
    rng = random.Random(state['seed'])
    stats = {stat: sum(rng.randint(1, 6) for _ in range(3)) for stat in STAT_NAMES}
    return {'stats': stats}


def apply_class_bonus(state: HeroState) -> dict:
    boosted = dict(state['stats'])  # a copy, so we never change the old dict
    boosted[CLASS_BONUS[state['hero_class']]] += 2
    return {'stats': boosted}


def work_out_hp_and_gold(state: HeroState) -> dict:
    stats = state['stats']
    hp = 10 + stats['strength']
    if state['hero_class'] == 'warrior':
        hp += 5
    return {'hp': hp, 'gold': 10 + 2 * stats['wits']}


def choose_title(state: HeroState) -> dict:
    stats = state['stats']
    # max() returns the first stat with the top score, so ties go to
    # strength, then agility, then wits, which is the order of STAT_NAMES.
    best = max(STAT_NAMES, key=lambda stat: stats[stat])
    return {'title': TITLES[best]}


def write_sheet(state: HeroState) -> dict:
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
    builder = StateGraph(HeroState)
    builder.add_sequence(
        [roll_stats, apply_class_bonus, work_out_hp_and_gold, choose_title, write_sheet]
    )
    builder.add_edge(START, 'roll_stats')
    builder.add_edge('write_sheet', END)
    return builder.compile()


def create_hero(name: str, hero_class: HeroClass, seed: int | None = None) -> HeroState:
    if seed is None:
        seed = random.randrange(1_000_000)
    graph = build_graph()
    return graph.invoke({'name': name, 'hero_class': hero_class, 'seed': seed})
