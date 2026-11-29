"""Tests for day 3's exercises.

These use fake models and the built-in 'words' embedder, so they're
free, need no .env, and give the same results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.documents import Document
from langgraph.runtime import Runtime


class ListRetriever:
    """Stands in for a retriever: always finds the same documents, and
    remembers every search it was given."""

    def __init__(self, documents):
        self.documents = documents
        self.searches = []

    def invoke(self, search):
        self.searches.append(search)
        return self.documents


# ---------- Exercise 1: the lost property office ----------


def grade_entries(exercise, fake_model, *replies):
    entries = exercise.LEDGER[:2]
    model = fake_model(*replies)
    context = exercise.Context(model, ListRetriever(entries))
    update = exercise.grade(
        {'lost': 'a blue scarf', 'documents': entries}, Runtime(context=context)
    )
    return update, model


def test_ex1_keeps_only_the_matches(load, fake_model):
    exercise = load('ex1_the_lost_property')
    update, model = grade_entries(
        exercise, fake_model, exercise.Match(matches=False), exercise.Match(matches=True)
    )
    assert 'documents' in update, "return the entries you kept under 'documents'"
    assert [entry.metadata['entry'] for entry in update['documents']] == [2]


def test_ex1_grades_each_entry_on_its_own(load, fake_model):
    exercise = load('ex1_the_lost_property')
    update, model = grade_entries(
        exercise, fake_model, exercise.Match(matches=True), exercise.Match(matches=True)
    )
    assert len(model.prompts) == 2, 'one grading call for each entry'
    system, asked = model.prompts[1]
    assert system.text == exercise.MATCH_PROMPT
    assert asked.text == (
        'Lost: a blue scarf\n\n<entry>\n'
        'A long blue scarf with silver stripes, found by the well on the green.\n</entry>'
    )
    assert len(update['documents']) == 2


def test_ex1_a_reply_that_isnt_a_match_is_left_out(load, fake_model):
    exercise = load('ex1_the_lost_property')
    update, model = grade_entries(exercise, fake_model, 'Hmm, maybe?', exercise.Match(matches=True))
    assert [entry.metadata['entry'] for entry in update['documents']] == [2], (
        "use include_raw=True, and leave an entry out when result['parsed'] is None"
    )


def test_ex1_nothing_matches(load, fake_model):
    exercise = load('ex1_the_lost_property')
    model = fake_model(exercise.Match(matches=False), exercise.Match(matches=False))
    context = exercise.Context(model, ListRetriever(exercise.LEDGER[:2]))
    result = exercise.build_graph().invoke({'lost': 'a blue scarf'}, context=context)
    assert result['answer'] == exercise.NOTHING_FOUND


# ---------- Exercise 2: the map room ----------


def test_ex2_route_after_grading(load):
    exercise = load('ex2_the_map_room')
    note = Document('The ford at Stony Bend.')
    assert exercise.route_after_grading({'documents': [note], 'searches': 3}) == 'answer'
    assert exercise.route_after_grading({'documents': [], 'searches': 1}) == 'rewrite'
    assert exercise.route_after_grading({'documents': [], 'searches': 3}) == 'give_up'


def test_ex2_rewrite(load, fake_model):
    exercise = load('ex2_the_map_room')
    model = fake_model('  ford river crossing  ')
    update = exercise.rewrite(
        {'question': 'How do I get over the water?'}, Runtime(context=exercise.Context(model, None))
    )
    assert update == {'search': 'ford river crossing'}, "return the new search under 'search'"
    system, question = model.prompts[0]
    assert system.text == exercise.REWRITE_PROMPT
    assert question.text == 'How do I get over the water?'


def test_ex2_an_empty_rewrite_searches_for_the_question(load, fake_model):
    exercise = load('ex2_the_map_room')
    model = fake_model('')
    update = exercise.rewrite(
        {'question': 'Where is the ford?'}, Runtime(context=exercise.Context(model, None))
    )
    assert update == {'search': 'Where is the ford?'}


def test_ex2_a_second_search_finds_it(load, fake_model):
    exercise = load('ex2_the_map_room')
    grade = exercise.Grade
    model = fake_model(
        grade(relevant=False),
        'ford river',
        grade(relevant=True),
        'Wade across at the ford at Stony Bend.',
    )
    retriever = ListRetriever(exercise.MAP_NOTES[:1])
    result = exercise.build_graph().invoke(
        {'question': 'How do I get over the water?'}, context=exercise.Context(model, retriever)
    )
    assert retriever.searches == ['How do I get over the water?', 'ford river']
    assert result['answer'] == 'Wade across at the ford at Stony Bend.'


def test_ex2_gives_up_after_three_searches(load, fake_model):
    exercise = load('ex2_the_map_room')
    no = exercise.Grade(relevant=False)
    model = fake_model(no, 'bridge', no, 'crossing', no)
    retriever = ListRetriever(exercise.MAP_NOTES[:1])
    result = exercise.build_graph().invoke(
        {'question': 'Is there a dragon?'}, context=exercise.Context(model, retriever)
    )
    assert retriever.searches == ['Is there a dragon?', 'bridge', 'crossing']
    assert result['answer'] == exercise.DONT_KNOW
