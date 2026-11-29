"""Tests for day 4's exercises.

These use fake models, so they're free, need no .env, and give the same
results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.runtime import Runtime


class ListRetriever:
    """Stands in for a retriever: always finds the same documents."""

    def __init__(self, documents):
        self.documents = documents

    def invoke(self, question):
        return self.documents


# ---------- Exercise 1: the notary ----------


def test_ex1_a_good_answer_has_no_problems(load):
    exercise = load('ex1_the_notary')
    assert (
        exercise.check_citations('The Thatchers own it [1]. It passes to the eldest [1].', 2) == []
    )


def test_ex1_every_sentence_needs_a_citation(load):
    exercise = load('ex1_the_notary')
    problems = exercise.check_citations(
        'The Thatchers own it. It passes to the eldest [1]. Ask!', 2
    )
    assert problems == ['Sentence 1 cites no source.', 'Sentence 3 cites no source.']


def test_ex1_made_up_deeds(load):
    exercise = load('ex1_the_notary')
    problems = exercise.check_citations('Marta owns it [3]. She paid gold [0][3].', 2)
    assert problems == ['There is no deed [3].', 'There is no deed [0].'], (
        'each made-up number once, in the order it first appears'
    )


def test_ex1_both_kinds_of_problem(load):
    exercise = load('ex1_the_notary')
    problems = exercise.check_citations('It is common land. Anyone may graze there [5].', 1)
    assert problems == ['Sentence 1 cites no source.', 'There is no deed [5].']


def test_ex1_i_dont_know_needs_no_citations(load):
    exercise = load('ex1_the_notary')
    assert exercise.check_citations("I don't know.", 2) == []


def test_ex1_the_graph_checks_the_answer(load, fake_model):
    exercise = load('ex1_the_notary')
    context = exercise.Context(
        fake_model('The Thatchers own it.'), ListRetriever(exercise.DEEDS[:2])
    )
    result = exercise.build_graph().invoke({'question': 'Who owns the mill?'}, context=context)
    assert result['problems'] == ['Sentence 1 cites no source.']


# ---------- Exercise 2: the magistrate ----------


def run_check(exercise, answer, fake_model, *replies):
    model = fake_model(*replies)
    context = exercise.Context(model, ListRetriever([]))
    state = {'question': 'How long can I stay?', 'documents': exercise.LAWS[2:4], 'answer': answer}
    return exercise.check(state, Runtime(context=context)), model


def test_ex2_a_supported_answer_passes(load, fake_model):
    exercise = load('ex2_the_magistrate')
    verdict = exercise.Verdict(supported=True, reason='It is in law 9.')
    update, model = run_check(exercise, 'Three nights, tax free [1].', fake_model, verdict)
    assert update == {'problems': []}
    system, asked = model.prompts[0]
    assert system.text == exercise.CHECK_PROMPT
    assert asked.text == (
        f'{exercise.sources_block(exercise.LAWS[2:4])}\n\n'
        '<answer>\nThree nights, tax free [1].\n</answer>'
    )


def test_ex2_an_unsupported_answer_fails(load, fake_model):
    exercise = load('ex2_the_magistrate')
    verdict = exercise.Verdict(supported=False, reason='The laws say three nights, not five.')
    update, model = run_check(exercise, 'Five nights [1].', fake_model, verdict)
    assert update == {'problems': ['Not in the sources: The laws say three nights, not five.']}


def test_ex2_a_reply_that_isnt_a_verdict_fails(load, fake_model):
    exercise = load('ex2_the_magistrate')
    update, model = run_check(exercise, 'Three nights [1].', fake_model, 'Looks fine to me!')
    assert update == {'problems': ['The answer could not be checked.']}


def test_ex2_bad_citations_skip_the_model(load, fake_model):
    exercise = load('ex2_the_magistrate')
    update, model = run_check(exercise, 'Three nights [4].', fake_model)
    assert update == {'problems': ['There is no source [4].']}
    assert model.prompts == [], "don't call the model when check_citations finds problems"


def test_ex2_i_dont_know_passes(load, fake_model):
    exercise = load('ex2_the_magistrate')
    update, model = run_check(exercise, "I don't know.", fake_model)
    assert update == {'problems': []}
    assert model.prompts == []


def test_ex2_route_after_check(load):
    exercise = load('ex2_the_magistrate')
    assert exercise.route_after_check({'problems': [], 'answers': 2}) == 'done'
    assert exercise.route_after_check({'problems': ['Bad.'], 'answers': 1}) == 'answer'
    assert exercise.route_after_check({'problems': ['Bad.'], 'answers': 2}) == 'give_up'


def test_ex2_a_second_try_passes(load, fake_model):
    exercise = load('ex2_the_magistrate')
    model = fake_model(
        'Five nights.',
        'Three nights [1].',
        exercise.Verdict(supported=True, reason='Law 9.'),
    )
    context = exercise.Context(model, ListRetriever(exercise.LAWS[2:4]))
    result = exercise.build_graph().invoke({'question': 'How long can I stay?'}, context=context)
    assert result['answer'] == 'Three nights [1].'
    assert 'Your last answer was rejected: The answer cites no sources.' in model.prompts[1][0].text


def test_ex2_gives_up_after_two_answers(load, fake_model):
    exercise = load('ex2_the_magistrate')
    no = exercise.Verdict(supported=False, reason='Not in the laws.')
    model = fake_model('Five nights [1].', no, 'Six nights [1].', no)
    context = exercise.Context(model, ListRetriever(exercise.LAWS[2:4]))
    result = exercise.build_graph().invoke({'question': 'How long can I stay?'}, context=context)
    assert result['answer'] == exercise.GIVE_UP
