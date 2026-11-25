"""Tests for the day 5 capstone: the Hollowmere hero creator.

Run the tests for one step at a time as you go:

    uv run pytest week01_graphs_without_llm -k step1
    uv run pytest week01_graphs_without_llm -k step2
    ...

Or the whole capstone:

    uv run pytest week01_graphs_without_llm -k capstone
"""

import random

import pytest
from langgraph.graph.state import CompiledStateGraph


def test_capstone_step1_roll_stats_gives_three_stats(character):
    result = character.roll_stats({"seed": 1})
    assert set(result) == {"stats"}, "roll_stats should only return the 'stats' key"
    assert set(result["stats"]) == {"strength", "agility", "wits"}


def test_capstone_step1_roll_stats_in_range(character):
    for seed in range(50):
        for value in character.roll_stats({"seed": seed})["stats"].values():
            assert 3 <= value <= 18


def test_capstone_step1_same_seed_same_stats(character):
    assert character.roll_stats({"seed": 42}) == character.roll_stats({"seed": 42})


def test_capstone_step1_rolls_in_the_right_order(character):
    rng = random.Random(7)
    expected = {stat: sum(rng.randint(1, 6) for _ in range(3)) for stat in ["strength", "agility", "wits"]}
    assert character.roll_stats({"seed": 7}) == {"stats": expected}


@pytest.mark.parametrize(
    ("hero_class", "boosted"),
    [("warrior", "strength"), ("rogue", "agility"), ("mage", "wits")],
)
def test_capstone_step2_class_bonus(character, hero_class, boosted):
    stats = {"strength": 10, "agility": 10, "wits": 10}
    result = character.apply_class_bonus({"hero_class": hero_class, "stats": stats})
    expected = {"strength": 10, "agility": 10, "wits": 10, boosted: 12}
    assert result == {"stats": expected}


def test_capstone_step2_does_not_change_the_old_stats(character):
    stats = {"strength": 10, "agility": 10, "wits": 10}
    character.apply_class_bonus({"hero_class": "mage", "stats": stats})
    assert stats == {"strength": 10, "agility": 10, "wits": 10}, "Make a copy before changing it"


def test_capstone_step3_hp_and_gold(character):
    state = {"hero_class": "mage", "stats": {"strength": 8, "agility": 11, "wits": 15}}
    assert character.work_out_hp_and_gold(state) == {"hp": 18, "gold": 40}


def test_capstone_step3_warriors_get_extra_hp(character):
    state = {"hero_class": "warrior", "stats": {"strength": 8, "agility": 11, "wits": 15}}
    assert character.work_out_hp_and_gold(state)["hp"] == 23


@pytest.mark.parametrize(
    ("stats", "title"),
    [
        ({"strength": 15, "agility": 10, "wits": 10}, "the Strong"),
        ({"strength": 10, "agility": 15, "wits": 10}, "the Swift"),
        ({"strength": 10, "agility": 10, "wits": 15}, "the Clever"),
        ({"strength": 12, "agility": 12, "wits": 12}, "the Strong"),
        ({"strength": 9, "agility": 14, "wits": 14}, "the Swift"),
    ],
)
def test_capstone_step4_title(character, stats, title):
    assert character.choose_title({"stats": stats}) == {"title": title}


def test_capstone_step5_sheet(character):
    state = {
        "name": "Ada",
        "hero_class": "mage",
        "title": "the Clever",
        "stats": {"strength": 8, "agility": 11, "wits": 17},
        "hp": 18,
        "gold": 44,
    }
    expected = (
        "=== Ada the Clever ===\n"
        "Class:    Mage\n"
        "Strength: 8\n"
        "Agility:  11\n"
        "Wits:     17\n"
        "HP:       18\n"
        "Gold:     44"
    )
    assert character.write_sheet(state) == {"sheet": expected}


def test_capstone_step6_build_graph_returns_compiled_graph(character):
    assert isinstance(character.build_graph(), CompiledStateGraph)


def test_capstone_step6_graph_shape(character):
    edges = {(e.source, e.target) for e in character.build_graph().get_graph().edges}
    assert edges == {
        ("__start__", "roll_stats"),
        ("roll_stats", "apply_class_bonus"),
        ("apply_class_bonus", "work_out_hp_and_gold"),
        ("work_out_hp_and_gold", "choose_title"),
        ("choose_title", "write_sheet"),
        ("write_sheet", "__end__"),
    }


def test_capstone_step7_create_hero(character):
    hero = character.create_hero("Ada", "mage", seed=3)
    assert hero["name"] == "Ada"
    assert hero["hero_class"] == "mage"
    assert hero["seed"] == 3
    assert hero["sheet"].startswith(f"=== Ada {hero['title']} ===")


def test_capstone_step7_bonus_is_applied_in_the_full_run(character):
    mage = character.create_hero("Ada", "mage", seed=99)
    rogue = character.create_hero("Ada", "rogue", seed=99)
    assert mage["stats"]["wits"] == rogue["stats"]["wits"] + 2
    assert rogue["stats"]["agility"] == mage["stats"]["agility"] + 2


def test_capstone_step7_random_seed_when_none_given(character):
    hero = character.create_hero("Ada", "warrior")
    assert isinstance(hero["seed"], int)
    assert hero["hp"] >= 10 + 3 + 5
