import pytest


@pytest.fixture(scope="module")
def ex(load):
    return load("ex03_predict_the_output")


def test_you_made_a_prediction(ex):
    assert ex.PREDICTION is not None, "Fill in PREDICTION before running the tests."


def test_prediction_matches(ex):
    actual = ex.build_graph().invoke(ex.START_STATE)
    assert ex.PREDICTION == actual
