"""Tests for day 2's exercises.

These need no model, so they're free and need no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain_core.messages import HumanMessage

from grafholt.evals import evaluate
from grafholt.tracing import load_traces

# ---------- Exercise 1: a dataset from real visits ----------


@pytest.fixture
def dataset_exercise(load):
    return load('ex1_the_dataset')


@pytest.fixture
def visits(dataset_exercise):
    return load_traces(dataset_exercise.VISITS)


def test_ex1_question_of(dataset_exercise, visits):
    assert dataset_exercise.question_of(visits[0]) == 'Where is Herbs of the Whispering Wood?'
    assert dataset_exercise.question_of(visits[1]) == 'Do you have Pie Wars?'


def test_ex1_shelf_of(dataset_exercise, visits):
    assert dataset_exercise.shelf_of(visits[0]) == 'shelf 3, by the window'
    assert dataset_exercise.shelf_of(visits[1]) == 'not in the library'


def test_ex1_shelf_of_a_visit_with_no_look_up(dataset_exercise, visits):
    hilde = visits[4]
    assert dataset_exercise.shelf_of(hilde) is None, 'Hilde was answered without find_book'


def test_ex1_build_dataset(dataset_exercise, visits):
    assert dataset_exercise.build_dataset(visits) == [
        {
            'inputs': {'question': 'Where is Herbs of the Whispering Wood?'},
            'reference_outputs': {'shelf': 'shelf 3, by the window'},
        },
        {
            'inputs': {'question': 'Do you have Pie Wars?'},
            'reference_outputs': {'shelf': 'not in the library'},
        },
        {
            'inputs': {'question': 'Where can I find One Hundred Pies?'},
            'reference_outputs': {'shelf': 'shelf 7, near the fire'},
        },
    ]


def test_ex1_leaves_out_failed_visits(dataset_exercise, visits):
    ivo = visits[5]
    assert dataset_exercise.build_dataset([ivo]) == [], "Ivo's visit failed: leave it out"


def test_ex1_leaves_out_repeats(dataset_exercise, visits):
    brin, marta = visits[0], visits[3]
    dataset = dataset_exercise.build_dataset([brin, marta])
    assert len(dataset) == 1, 'Brin and Marta asked the same question: keep it once'


# ---------- Exercise 2: score the librarian ----------


@pytest.fixture
def scoring(load):
    return load('ex2_the_evaluators')


def shelf_score(scoring, answer: str, shelf: str) -> dict:
    return scoring.names_the_shelf(
        inputs={'question': 'Where is it?'},
        outputs={'answer': answer},
        reference_outputs={'shelf': shelf},
    )


def test_ex2_names_the_shelf(scoring):
    score = shelf_score(
        scoring, "You'll find it on Shelf 3, by the window.", 'shelf 3, by the window'
    )
    assert score['key'] == 'names_the_shelf'
    assert score['score'] is True, 'shelf 3 is in the answer (compare in lower case)'
    assert score['comment'] == 'expected: shelf 3'


def test_ex2_wrong_shelf(scoring):
    score = shelf_score(scoring, "It's on shelf 4.", 'shelf 3, by the window')
    assert score['score'] is False


def test_ex2_not_in_the_library(scoring):
    for answer in ["Sorry, that book isn't here.", 'We do not have it.']:
        score = shelf_score(scoring, answer, 'not in the library')
        assert score['score'] is True, f'{answer!r} says the book is not there'
        assert score['comment'] == 'expected: not in the library'


def test_ex2_made_up_shelf(scoring):
    score = shelf_score(scoring, "It isn't on shelf 2, it's on shelf 9.", 'not in the library')
    assert score['score'] is False, 'a book that is not in the library has no shelf'


def sentence_score(scoring, answer: str) -> dict:
    return scoring.one_sentence(inputs={}, outputs={'answer': answer}, reference_outputs={})


def test_ex2_one_sentence(scoring):
    score = sentence_score(scoring, 'It is on shelf 3, by the window!')
    assert score['key'] == 'one_sentence'
    assert score['score'] is True
    assert score['comment'] == 'sentences: 1'


def test_ex2_two_sentences(scoring):
    score = sentence_score(scoring, 'It is on shelf 3. Enjoy it!')
    assert score['score'] is False
    assert score['comment'] == 'sentences: 2'


def test_ex2_runs_with_the_evaluator_runner(scoring, fake_model, tool_call):
    graph = scoring.build_graph()
    model = fake_model(tool_call('find_book', title='One Hundred Pies'), 'Shelf 7, near the fire!')
    context = scoring.Context(model)

    def target(inputs: dict) -> dict:
        result = graph.invoke({'messages': [HumanMessage(inputs['question'])]}, context=context)
        return {'answer': result['messages'][-1].text}

    dataset = [
        {
            'inputs': {'question': 'Where is One Hundred Pies?'},
            'reference_outputs': {'shelf': 'shelf 7, near the fire'},
        }
    ]
    results = evaluate(target, dataset, [scoring.names_the_shelf, scoring.one_sentence])
    assert [score['score'] for score in results[0]['scores']] == [1.0, 1.0]
