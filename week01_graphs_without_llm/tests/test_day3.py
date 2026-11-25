"""Tests for day 3.

    uv run pytest week01_graphs_without_llm -k day3
"""

from typing import TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


# ---------- Exercise 1: text pipeline ----------


@pytest.fixture(scope="module")
def ex1(load):
    return load("day3_ex1_text_pipeline")


def test_day3_ex1_build_graph_returns_compiled_graph(ex1):
    assert isinstance(ex1.build_graph(), CompiledStateGraph)


def test_day3_ex1_graph_has_the_three_nodes_in_order(ex1):
    edges = {(e.source, e.target) for e in ex1.build_graph().get_graph().edges}
    assert edges == {
        ("__start__", "clean"),
        ("clean", "count"),
        ("count", "summarise"),
        ("summarise", "__end__"),
    }


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("Hello", "hello"),
        ("  The   quick brown\nFox  ", "the quick brown fox"),
        ("\tTabs\tand\n\nnewlines ", "tabs and newlines"),
        ("   ", ""),
    ],
)
def test_day3_ex1_clean_node(ex1, raw, clean):
    assert ex1.clean({"raw": raw}) == {"clean": clean}


def test_day3_ex1_count_node(ex1):
    assert ex1.count({"clean": "the quick brown fox"}) == {
        "word_count": 4,
        "char_count": 19,
        "longest_word": "quick",
    }


def test_day3_ex1_count_node_tie_goes_to_first_word(ex1):
    assert ex1.count({"clean": "abc xyz"})["longest_word"] == "abc"


def test_day3_ex1_count_node_empty_text(ex1):
    assert ex1.count({"clean": ""}) == {"word_count": 0, "char_count": 0, "longest_word": ""}


def test_day3_ex1_full_run(ex1):
    result = ex1.build_graph().invoke({"raw": "  The   quick brown\nFox  "})
    assert result["summary"] == "4 words, 19 characters, longest word: quick"
    assert result["raw"] == "  The   quick brown\nFox  "


def test_day3_ex1_full_run_empty_input(ex1):
    result = ex1.build_graph().invoke({"raw": "  "})
    assert result["summary"] == "0 words, 0 characters, longest word: -"


def test_day3_ex1_nodes_return_only_what_they_change(ex1):
    assert set(ex1.clean({"raw": "x"})) == {"clean"}
    assert "raw" not in ex1.count({"raw": "x", "clean": "x"})


# ---------- Exercise 2: watch it run ----------


class Counter(TypedDict):
    n: int


@pytest.fixture(scope="module")
def counter_graph():
    def one(s):
        return {"n": s["n"] + 1}

    def two(s):
        return {"n": s["n"] * 2}

    def three(s):
        return {"n": s["n"] - 3}

    builder = StateGraph(Counter)
    builder.add_sequence([("one", one), ("two", two), ("three", three)])
    builder.add_edge(START, "one")
    builder.add_edge("three", END)
    return builder.compile()


def test_day3_ex2_nodes_in_order(load, counter_graph):
    ex = load("day3_ex2_watch_it_run")
    assert ex.nodes_in_order(counter_graph, {"n": 0}) == ["one", "two", "three"]


def test_day3_ex2_changes_made_by(load, counter_graph):
    ex = load("day3_ex2_watch_it_run")
    assert ex.changes_made_by(counter_graph, {"n": 5}, "one") == {"n": 6}
    assert ex.changes_made_by(counter_graph, {"n": 5}, "two") == {"n": 12}
    assert ex.changes_made_by(counter_graph, {"n": 5}, "three") == {"n": 9}


def test_day3_ex2_changes_made_by_unknown_node(load, counter_graph):
    ex = load("day3_ex2_watch_it_run")
    assert ex.changes_made_by(counter_graph, {"n": 5}, "four") is None
