import pytest


@pytest.fixture(scope="module")
def ex(load):
    return load("ex02_fix_the_graph")


def test_graph_compiles(ex):
    ex.build_graph()


def test_shout_returns_a_dict(ex):
    assert ex.shout({"message": "hi"}) == {"message": "HI"}


def test_exclaim_writes_the_right_key(ex):
    assert ex.exclaim({"message": "HI"}) == {"message": "HI!!!"}


def test_full_run(ex):
    assert ex.build_graph().invoke({"message": "hello"}) == {"message": "HELLO!!!"}
