"""Acceptance tests for challenge C: the claims pipeline.

They use a scripted fake model that answers by the kit's schema you ask
for, so they need no real model. From this challenge's folder:

    uv run pytest                 # your starter/
    uv run pytest --solutions     # the reference solution
    uv run pytest --evals         # also the evals, with your real model
"""

import json
import re
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
from langgraph.types import Command

TRUTH = json.loads((Path(__file__).resolve().parent.parent / 'data' / 'truth.json').read_text())

# The plain text of each claim PDF, written for the tests, so they never
# change. The evals use what docling really read, in data/claims_read/.
TEST_CLAIMS = Path(__file__).resolve().parent / 'claims'


def claims_of(kind: str) -> list[str]:
    return [claim_id for claim_id, truth in TRUTH.items() if truth['kind'] == kind]


@pytest.fixture
def kit(challenge):
    return challenge('kit')


@pytest.fixture
def pipeline(challenge):
    return challenge('pipeline')


class Adjuster:
    """Reads claims like a good clerk, with two slips: the first time it
    reads a "misread" claim it writes the date the wrong way round, and it
    is unsure of water-damaged forms. Its fraud check flags anyone whose
    past claims, shown to it, number three or more."""

    def __init__(self, kit):
        self.kit = kit
        self.readings: dict[str, int] = {}
        self.stubborn: set[str] = set()

    def __call__(self, schema: str, text: str):
        kit = self.kit
        if schema == 'ClaimFields':
            claim_id = re.search(r'CL-\d{3}', text).group()
            self.readings[claim_id] = self.readings.get(claim_id, 0) + 1
            truth = TRUTH[claim_id]
            fields = dict(truth['fields'])
            first_misread = truth['kind'] == 'misread' and self.readings[claim_id] == 1
            if first_misread or claim_id in self.stubborn:
                year, month, day = fields['incident_date'].split('-')
                fields['incident_date'] = f'{day}/{month}/{year}'

            confidence = 0.5 if truth['kind'] == 'smudged' else 0.95
            return kit.ClaimFields(claim_id=claim_id, confidence=confidence, **fields)

        if schema == 'FraudCheck':
            past = set(re.findall(r'OLD-\w+', text))
            if len(past) >= 3:
                return kit.FraudCheck(signals=[f'{len(past)} claims this year'], risk='high')

            return kit.FraudCheck(signals=[], risk='low')

        raise AssertionError(f'Asked for an unexpected schema: {schema!r}')


def run(pipeline, model, batch):
    graph = pipeline.build_graph(model)
    config = {'configurable': {'thread_id': str(uuid.uuid4())}}
    return graph, config, graph.invoke({'batch': batch}, config)


@pytest.fixture
def processed(kit, pipeline, scripted_model):
    adjuster = Adjuster(kit)
    model = scripted_model(adjuster)
    graph, config, result = run(pipeline, model, kit.load_batch(TEST_CLAIMS))
    return SimpleNamespace(
        graph=graph, config=config, result=result, model=model, adjuster=adjuster
    )


# ---------- Decisions ----------


def test_every_claim_gets_a_decision(processed):

    assert sorted(processed.result['decisions']) == sorted(TRUTH)


def test_decisions_are_accurate(processed):

    right = [
        claim_id
        for claim_id, decision in processed.result['decisions'].items()
        if decision.outcome == TRUTH[claim_id]['outcome']
    ]
    wrong = sorted(set(TRUTH) - set(right))
    assert len(right) / len(TRUTH) >= 0.95, f'Wrong decisions: {wrong}'


def test_payouts_are_right(processed):

    for claim_id, decision in processed.result['decisions'].items():
        if decision.outcome == 'approve':
            assert decision.payout == pytest.approx(TRUTH[claim_id]['payout']), claim_id
        else:
            assert decision.payout == 0, claim_id


def test_rejections_say_why(processed):

    for claim_id in claims_of('not_covered') + claims_of('expired') + claims_of('unknown_policy'):
        decision = processed.result['decisions'][claim_id]
        assert decision.outcome == 'reject', claim_id
        assert decision.reasons, f'{claim_id} was rejected with no reason.'


# ---------- Self-correction ----------


def test_a_misread_claim_is_read_again(processed):

    for claim_id in claims_of('misread'):
        assert processed.adjuster.readings[claim_id] == 2, claim_id
        assert processed.result['decisions'][claim_id].outcome == 'approve'

    for claim_id in claims_of('clean'):
        assert processed.adjuster.readings[claim_id] == 1, (
            f'{claim_id} passed every check, so needs one reading.'
        )


def test_rereading_stops(kit, pipeline, scripted_model):
    adjuster = Adjuster(kit)
    claim_id = claims_of('clean')[0]
    adjuster.stubborn = {claim_id}
    batch = [document for document in kit.load_batch(TEST_CLAIMS) if document.claim_id == claim_id]

    _graph, _config, result = run(pipeline, scripted_model(adjuster), batch)

    assert adjuster.readings[claim_id] <= 1 + kit.MAX_RETRIES
    assert result['decisions'][claim_id].outcome != 'approve'


# ---------- Fraud ----------


def test_the_fraud_check_sees_past_claims(processed):

    for claim_id in claims_of('fraud'):
        decision = processed.result['decisions'][claim_id]
        assert decision.outcome == 'review', claim_id
        assert decision.fraud_risk == 'high', claim_id

    asked = processed.model.asked_for('FraudCheck')
    assert asked, 'The fraud investigator was never asked.'
    assert len(asked) <= len(TRUTH) - len(claims_of('unknown_policy')), (
        'A claim with no policy needs no fraud check.'
    )


# ---------- People review the doubtful ones ----------


def test_doubtful_claims_wait_for_a_person(processed):

    waiting = processed.result['__interrupt__'][0].value['review']
    assert sorted(item['claim_id'] for item in waiting) == sorted(
        claims_of('fraud') + claims_of('smudged')
    )
    assert all(item['reasons'] for item in waiting)


def test_a_persons_decision_is_final(processed):
    smudged, other_smudged = claims_of('smudged')
    fraud = claims_of('fraud')[0]

    verdicts = {smudged: 'approve', other_smudged: 'reject', fraud: 'reject'}
    result = processed.graph.invoke(Command(resume={'decisions': verdicts}), processed.config)

    decisions = result['decisions']
    assert decisions[smudged].outcome == 'approve'
    assert decisions[smudged].payout == pytest.approx(TRUTH[smudged]['fields']['amount_claimed'])
    assert decisions[other_smudged].outcome == 'reject'
    assert decisions[fraud].outcome == 'reject'
    assert decisions[smudged].audit[-1].step == 'review'


def test_a_clean_batch_needs_no_one(kit, pipeline, scripted_model):
    clean = set(claims_of('clean')[:3])
    batch = [document for document in kit.load_batch(TEST_CLAIMS) if document.claim_id in clean]

    _graph, _config, result = run(pipeline, scripted_model(Adjuster(kit)), batch)

    assert '__interrupt__' not in result
    assert all(decision.outcome == 'approve' for decision in result['decisions'].values())


# ---------- The audit trail ----------


def test_every_decision_has_an_audit_trail(processed):

    for claim_id, decision in processed.result['decisions'].items():
        steps = [entry.step for entry in decision.audit]
        for step in ('extract', 'validate', 'decide'):
            assert step in steps, f'{claim_id} has no {step} entry.'

        assert steps.index('extract') < steps.index('validate') < steps.index('decide'), claim_id
        if decision.fraud_risk != 'unknown':
            assert 'fraud' in steps, claim_id

    for claim_id in claims_of('misread'):
        steps = [entry.step for entry in processed.result['decisions'][claim_id].audit]
        assert steps.count('extract') == 2, f'{claim_id}: log every reading.'


# ---------- Throughput ----------


def test_the_batch_is_processed_in_parallel(kit, pipeline, scripted_model):
    model = scripted_model(Adjuster(kit), delay=0.05)

    began = time.perf_counter()
    run(pipeline, model, kit.load_batch(TEST_CLAIMS))
    took = time.perf_counter() - began

    one_by_one = len(model.calls) * 0.05
    assert took < one_by_one / 3, (
        f'{took:.1f}s for work that takes {one_by_one:.1f}s one claim at a time.'
    )


# ---------- The evals, with your real model (run with --evals) ----------


@pytest.mark.evals
def test_the_pipeline_with_a_real_model(kit, pipeline):
    from grafholt.llm import get_model

    graph = pipeline.build_graph(get_model())
    config = {'configurable': {'thread_id': str(uuid.uuid4())}, 'max_concurrency': 4}
    # The real batch, as docling read it from the PDFs, mistakes and all.
    result = graph.invoke({'batch': kit.load_batch()}, config)

    decisions = result['decisions']
    right = [
        claim_id
        for claim_id, decision in decisions.items()
        if decision.outcome == TRUTH[claim_id]['outcome']
    ]
    wrong_approvals = [
        claim_id
        for claim_id, decision in decisions.items()
        if decision.outcome == 'approve' and TRUTH[claim_id]['outcome'] != 'approve'
    ]
    print(f'\n{len(right)} of {len(TRUTH)} right. Approved in error: {wrong_approvals}')
    assert len(right) / len(TRUTH) >= 0.8
    assert not wrong_approvals, 'Paying a claim that should not be paid is the costliest mistake.'
