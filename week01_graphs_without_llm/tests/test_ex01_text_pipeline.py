import pytest
from langgraph.graph.state import CompiledStateGraph


@pytest.fixture(scope="module")
def ex(load):
    return load("ex01_text_pipeline")


def test_build_graph_returns_compiled_graph(ex):
    assert isinstance(ex.build_graph(), CompiledStateGraph)


def test_graph_has_the_three_nodes_in_order(ex):
    g = ex.build_graph().get_graph()
    edges = {(e.source, e.target) for e in g.edges}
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
def test_clean_node(ex, raw, clean):
    assert ex.clean({"raw": raw}) == {"clean": clean}


def test_count_node(ex):
    assert ex.count({"clean": "the quick brown fox"}) == {
        "word_count": 4,
        "char_count": 19,
        "longest_word": "quick",
    }


def test_count_node_tie_goes_to_first_word(ex):
    assert ex.count({"clean": "abc xyz"})["longest_word"] == "abc"


def test_count_node_empty_text(ex):
    assert ex.count({"clean": ""}) == {"word_count": 0, "char_count": 0, "longest_word": ""}


def test_full_run(ex):
    result = ex.build_graph().invoke({"raw": "  The   quick brown\nFox  "})
    assert result["summary"] == "4 words, 19 characters, longest word: quick"
    # The original input is still in the final state.
    assert result["raw"] == "  The   quick brown\nFox  "


def test_full_run_empty_input(ex):
    result = ex.build_graph().invoke({"raw": "  "})
    assert result["summary"] == "0 words, 0 characters, longest word: -"


def test_nodes_return_only_what_they_change(ex):
    """A node should return its own updates, not a copy of the whole state."""
    assert set(ex.clean({"raw": "x"})) == {"clean"}
    assert "raw" not in ex.count({"raw": "x", "clean": "x"})
