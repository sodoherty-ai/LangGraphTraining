"""Tests for day 2's exercises.

These use the built-in 'words' embedder, whatever your .env says, so
they're free, need no setup, and give the same scores every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langgraph.store.memory import InMemoryStore

from lanternfell.embeddings import WordEmbeddings, memory_index


@pytest.fixture
def store():
    """A store that searches by meaning, with the 'words' embedder."""
    return InMemoryStore(index=memory_index(WordEmbeddings()))


# ---------- Exercise 1: the herbalist ----------


def test_ex1_every_herb_is_on_the_shelf(load):
    exercise = load('ex1_the_herbalist')
    shelf = exercise.stock_shelf(WordEmbeddings())
    items = shelf.search(exercise.SHELF, limit=20)
    assert sorted(item.key for item in items) == sorted(exercise.HERBS), 'one item per herb'
    assert shelf.get(exercise.SHELF, 'yarrow').value == {'text': exercise.HERBS['yarrow']}


def test_ex1_the_shelf_searches_by_meaning(load):
    exercise = load('ex1_the_herbalist')
    shelf = exercise.stock_shelf(WordEmbeddings())
    results = shelf.search(exercise.SHELF, query='sleep', limit=1)
    assert results[0].score is not None, 'make the store with index=memory_index(embeddings)'


@pytest.mark.parametrize(
    'ailment, herb',
    [
        ('My head is hot with a fever.', 'feverfew'),
        ('I cannot sleep.', 'chamomile'),
        ('This cut will not stop bleeding.', 'yarrow'),
        ('My stomach is upset.', 'peppermint'),
        ('I think a bone is broken.', 'comfrey'),
    ],
)
def test_ex1_find_cure(load, ailment, herb):
    exercise = load('ex1_the_herbalist')
    shelf = exercise.stock_shelf(WordEmbeddings())
    assert exercise.find_cure(shelf, ailment) == herb


# ---------- Exercise 2: the forgetful sage ----------


def taught(exercise, store):
    for text, topic in exercise.LESSONS:
        exercise.learn(store, text, topic)

    return store


def test_ex2_learn(load, store):
    exercise = load('ex2_the_forgetful_sage')
    exercise.learn(store, 'Wolves fear fire.', 'nature')
    exercise.learn(store, 'Wolves fear fire.', 'nature')
    items = store.search(exercise.SAGE)
    assert len(items) == 2, 'use a new str(uuid4()) key for every memory'
    assert items[0].value == {'text': 'Wolves fear fire.', 'topic': 'nature'}


def test_ex2_recall_closest_first(load, store):
    exercise = load('ex2_the_forgetful_sage')
    taught(exercise, store)
    memories = exercise.recall(store, 'Who built the Watchtower?')
    assert memories == [
        'The old king Aldric built the Watchtower.',
        'The Watchtower bell has not rung for a hundred years.',
    ]


def test_ex2_recall_drops_weak_matches(load, store):
    exercise = load('ex2_the_forgetful_sage')
    taught(exercise, store)
    assert exercise.recall(store, 'When does the river flood?') == [
        'The river floods every spring, when the snow melts.'
    ], 'keep only scores >= MIN_SCORE'
    assert exercise.recall(store, 'What is for dinner?') == []


def test_ex2_recall_by_topic(load, store):
    exercise = load('ex2_the_forgetful_sage')
    taught(exercise, store)
    assert exercise.recall(store, 'Tell me about King Aldric', topic='history') == [
        'The old king Aldric built the Watchtower.',
        'King Aldric lost the rusty key in the Crypt.',
    ]
    assert exercise.recall(store, 'Tell me about King Aldric', topic='nature') == [], (
        "pass filter={'topic': topic}"
    )


def test_ex2_answer(load, store):
    exercise = load('ex2_the_forgetful_sage')
    taught(exercise, store)
    assert exercise.answer(store, 'What do the wolves fear?') == (
        'I remember: Wolves in the Whispering Wood fear fire.'
    )
    assert exercise.answer(store, 'What is for dinner?') == exercise.NOTHING
