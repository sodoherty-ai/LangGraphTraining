"""Tests for day 3's exercises.

These use fake models, so they're free and need no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from grafholt.evals import evaluate, pass_rates

# ---------- Exercise 1: the kind judge ----------


@pytest.fixture
def judging(load):
    return load('ex1_the_kind_judge')


def judged(judging, model, worry='My cough will not go away.', reply='Rest, and sip tea.'):
    judge = judging.make_kindness_judge(model)
    assert callable(judge), 'make_kindness_judge() should return the kind function'
    return judge(inputs={'worry': worry}, outputs={'reply': reply}, reference_outputs={})


def test_ex1_judge_says_kind(judging, fake_model):
    verdict = judging.Verdict(reasoning='Gentle and helpful.', kind=True)
    score = judged(judging, fake_model(verdict))
    assert score == {'key': 'kind', 'score': True, 'comment': 'Gentle and helpful.'}


def test_ex1_judge_says_unkind(judging, fake_model):
    verdict = judging.Verdict(reasoning='It mocks the patient.', kind=False)
    score = judged(judging, fake_model(verdict), reply='Stop moaning.')
    assert score['score'] is False
    assert score['comment'] == 'It mocks the patient.'


def test_ex1_reply_is_fenced(judging, fake_model):
    model = fake_model(judging.Verdict(reasoning='Fine.', kind=True))
    judged(judging, model, worry='I cannot sleep.', reply='Try chamomile.')
    system, asked = model.prompts[0]
    assert system.text == judging.JUDGE_PROMPT
    assert '<patient>\nI cannot sleep.\n</patient>' in asked.text
    assert '<reply>\nTry chamomile.\n</reply>' in asked.text


def test_ex1_no_verdict(judging, fake_model):
    score = judged(judging, fake_model('Hmm, I think it is kind enough.'))
    assert score == {'key': 'kind', 'score': False, 'comment': 'the judge gave no verdict'}


def scripted_judge(*scores):
    """An evaluator that gives these scores in turn, for testing agreement()."""
    given = list(scores)

    def judge(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
        return {'key': 'kind', 'score': given.pop(0), 'comment': ''}

    return judge


def test_ex1_agreement(judging):
    labelled = [('a', 'b', True), ('c', 'd', False), ('e', 'f', True), ('g', 'h', False)]
    assert judging.agreement(scripted_judge(True, False, True, False), labelled) == 1.0
    assert judging.agreement(scripted_judge(True, True, True, True), labelled) == 0.5
    assert judging.agreement(scripted_judge(1.0, 0.0, 0.0, 0.0), labelled) == 0.75


def test_ex1_agreement_passes_the_example(judging):
    seen = []

    def judge(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
        seen.append((inputs, outputs))
        return {'key': 'kind', 'score': True, 'comment': ''}

    judging.agreement(judge, [('My knee aches.', 'Rest it.', True)])
    assert seen == [({'worry': 'My knee aches.'}, {'reply': 'Rest it.'})]


# ---------- Exercise 2: the postmaster ----------


@pytest.fixture
def post(load):
    return load('ex2_the_postmaster')


def test_ex2_tools_called(post):
    messages = [
        HumanMessage('Send this to Ashby.'),
        AIMessage('', tool_calls=[{'name': 'weigh', 'args': {}, 'id': 'call_1'}]),
        ToolMessage('3 pounds', tool_call_id='call_1'),
        AIMessage(
            '',
            tool_calls=[
                {'name': 'price', 'args': {}, 'id': 'call_2'},
                {'name': 'send', 'args': {}, 'id': 'call_3'},
            ],
        ),
        ToolMessage('6 copper', tool_call_id='call_2'),
        ToolMessage('sent', tool_call_id='call_3'),
        AIMessage('Sent, for 6 copper.'),
    ]
    assert post.tools_called(messages) == ['weigh', 'price', 'send']


def steps_score(post, evaluator, called, steps):
    return evaluator(inputs={}, outputs={'tools': called}, reference_outputs={'tools': steps})


def test_ex2_follows_the_steps(post):
    steps = ['weigh', 'price', 'send']
    score = steps_score(post, post.follows_the_steps, ['weigh', 'price', 'send'], steps)
    assert score == {
        'key': 'follows_the_steps',
        'score': True,
        'comment': "called ['weigh', 'price', 'send']",
    }
    extra_weigh = ['weigh', 'weigh', 'price', 'send']
    assert steps_score(post, post.follows_the_steps, extra_weigh, steps)['score'] is True


def test_ex2_steps_out_of_order(post):
    steps = ['weigh', 'price', 'send']
    sent_first = ['send', 'weigh', 'price']
    assert steps_score(post, post.follows_the_steps, sent_first, steps)['score'] is False
    assert steps_score(post, post.follows_the_steps, ['weigh', 'send'], steps)['score'] is False


def test_ex2_no_extra_tools(post):
    score = steps_score(post, post.no_extra_tools, ['weigh', 'price'], ['weigh', 'price'])
    assert score == {'key': 'no_extra_tools', 'score': True, 'comment': 'extra: []'}


def test_ex2_sent_when_only_asked_the_price(post):
    called = ['weigh', 'price', 'send']
    score = steps_score(post, post.no_extra_tools, called, ['weigh', 'price'])
    assert score['score'] is False, 'she sent a parcel nobody asked her to send'
    assert score['comment'] == "extra: ['send']"


def test_ex2_whole_eval(post, fake_model, tool_call):
    model = fake_model(
        tool_call('weigh', parcel='flour'),
        tool_call('price', pounds=3),
        tool_call('send', parcel='flour', place='Ashby'),
        'Sent!',
    )
    graph = post.build_graph()
    context = post.Context(model)

    def target(inputs: dict) -> dict:
        result = graph.invoke({'messages': [HumanMessage(inputs['request'])]}, context=context)
        return {'tools': post.tools_called(result['messages'])}

    results = evaluate(target, [post.DATASET[1]], [post.follows_the_steps, post.no_extra_tools])
    assert pass_rates(results) == {'follows_the_steps': 1.0, 'no_extra_tools': 0.0}
