import pytest


@pytest.fixture(scope="module")
def ex(load):
    return load("ex04_build_from_list")


def add(n):
    return lambda state: {"value": state["value"] + n}


def times(n):
    return lambda state: {"value": state["value"] * n}


def test_single_step(ex):
    graph = ex.build_pipeline([("plus_one", add(1))])
    assert graph.invoke({"value": 1}) == {"value": 2}


def test_order_matters(ex):
    a = ex.build_pipeline([("plus_one", add(1)), ("double", times(2))])
    b = ex.build_pipeline([("double", times(2)), ("plus_one", add(1))])
    assert a.invoke({"value": 5}) == {"value": 12}
    assert b.invoke({"value": 5}) == {"value": 11}


def test_long_pipeline(ex):
    steps = [(f"step_{i}", add(1)) for i in range(20)]
    assert ex.build_pipeline(steps).invoke({"value": 0}) == {"value": 20}


def test_node_names_are_kept(ex):
    graph = ex.build_pipeline([("first", add(1)), ("second", add(1))])
    assert {"first", "second"} <= set(graph.get_graph().nodes)


def test_edges_form_a_chain(ex):
    graph = ex.build_pipeline([("a", add(1)), ("b", add(1)), ("c", add(1))])
    edges = {(e.source, e.target) for e in graph.get_graph().edges}
    assert edges == {("__start__", "a"), ("a", "b"), ("b", "c"), ("c", "__end__")}


def test_empty_steps_raises(ex):
    with pytest.raises(ValueError):
        ex.build_pipeline([])
