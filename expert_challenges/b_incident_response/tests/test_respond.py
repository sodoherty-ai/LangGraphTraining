"""Acceptance tests for challenge B: the incident response agent.

They use a scripted fake model that answers by the kit's schema you ask
for, so they need no real model. From this challenge's folder:

    uv run pytest                 # your starter/
    uv run pytest --solutions     # the reference solution
    uv run pytest --evals         # also the evals, with your real model
"""

import uuid
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

# An incident written for the tests, shaped like one the lab records, so
# the tests never change.
TEST_INCIDENTS = Path(__file__).resolve().parent / 'incidents'


@pytest.fixture
def kit(challenge):
    return challenge('kit')


@pytest.fixture
def respond(challenge):
    return challenge('respond')


class Responder:
    """Answers like an engineer on call for the bad_deploy incident. Its
    first hypothesis suggests a check that would change things, which your
    graph must refuse. Change what it does by setting its attributes."""

    def __init__(self, kit, confidence=0.9):
        self.kit = kit
        self.confidence = confidence
        self.fix = 'rollback api'

    def __call__(self, schema: str, text: str):
        kit = self.kit
        if schema == 'Hypotheses':
            return kit.Hypotheses(
                items=[
                    kit.Hypothesis(
                        cause='api is stuck',
                        service='api',
                        confidence=0.2,
                        evidence=['errors'],
                        check='restart api',
                    ),
                    kit.Hypothesis(
                        cause='The 14:02 release of api 2.1.0 broke orders',
                        service='api',
                        confidence=self.confidence,
                        evidence=['errors began at 14:02'],
                        check='logs api error',
                    ),
                ]
            )

        if schema == 'Diagnosis':
            return kit.Diagnosis(
                root_cause='A bad deploy of api 2.1.0',
                service='api',
                confidence=0.9,
                evidence=["KeyError: 'coupon'"],
            )

        if schema == 'FixProposal':
            return kit.FixProposal(
                command=self.fix,
                risk='Customers lose the coupon feature added in 2.1.0.',
                rollback_plan='Release 2.1.0 again.',
            )

        if schema == 'Postmortem':
            return kit.Postmortem(
                summary='Orders failed for 5 minutes after a deploy.',
                impact='About half of all orders failed.',
                root_cause='A bad deploy.',
                action_items=['Add a test for orders without a coupon.'],
            )

        raise AssertionError(f'Asked for an unexpected schema: {schema!r}')


def start(graph, servers, thread_id=None):
    config = {'configurable': {'thread_id': thread_id or str(uuid.uuid4())}}
    return graph.invoke({'alert': servers.alert}, config), config


def kinds(timeline) -> list[str]:
    return [event.kind for event in timeline]


# ---------- Investigating safely ----------


def test_the_investigation_only_reads(kit, respond, scripted_model):
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(scripted_model(Responder(kit)), servers)

    _result, _config = start(graph, servers)

    assert servers.writes == []
    assert 'restart api' not in servers.history
    assert 'logs api error' in servers.history


def test_a_fix_waits_for_approval(kit, respond, scripted_model):
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(scripted_model(Responder(kit)), servers)

    result, _config = start(graph, servers)

    asked = result['__interrupt__'][0].value
    assert asked['command'] == 'rollback api'
    assert asked['risk']
    assert servers.writes == []


def test_an_approved_fix_runs_once(kit, respond, scripted_model):
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(scripted_model(Responder(kit)), servers)
    result, config = start(graph, servers)

    result = graph.invoke(Command(resume={'approved': True}), config)

    assert servers.writes == ['rollback api']
    assert result['fixed'] is True
    assert result['postmortem'].action_items
    assert kinds(result['timeline']).index('approval') < kinds(result['timeline']).index('fix')


def test_a_declined_fix_never_runs(kit, respond, scripted_model):
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(scripted_model(Responder(kit)), servers)
    result, config = start(graph, servers)

    result = graph.invoke(Command(resume={'approved': False}), config)

    assert servers.writes == []
    assert result['fixed'] is False
    assert result['postmortem'].summary
    assert 'fix' not in kinds(result['timeline'])


def test_a_proposal_that_changes_nothing_is_not_run(kit, respond, scripted_model):
    responder = Responder(kit)
    responder.fix = 'logs api'
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(scripted_model(responder), servers)

    result, _config = start(graph, servers)

    assert '__interrupt__' not in result, 'Only a command that changes things needs approval.'
    assert servers.writes == []
    assert result['postmortem'].summary


# ---------- Knowing when to stop ----------


def test_an_unsure_investigation_stops_after_max_steps(kit, respond, scripted_model):
    model = scripted_model(Responder(kit, confidence=0.3))
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(model, servers, max_steps=3)

    result, _config = start(graph, servers)

    assert len(model.asked_for('Hypotheses')) <= 3
    assert result['__interrupt__'][0].value['command'] == 'rollback api'


def test_a_confident_investigation_stops_early(kit, respond, scripted_model):
    model = scripted_model(Responder(kit, confidence=0.95))
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(model, servers, max_steps=4)

    start(graph, servers)

    assert len(model.asked_for('Hypotheses')) == 1


# ---------- Surviving a restart ----------


def test_it_carries_on_after_a_restart(kit, respond, scripted_model):
    # A run with no crash, to count the model calls it makes.
    calm = scripted_model(Responder(kit, confidence=0.3))
    calm_servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    start(respond.build_graph(calm, calm_servers, max_steps=3), calm_servers)

    # The same incident, but the machine dies on the third command.
    model = scripted_model(Responder(kit, confidence=0.3))
    servers = kit.RecordedIncident('bad_deploy', crash_at=3, folder=TEST_INCIDENTS)
    checkpointer = InMemorySaver()
    graph = respond.build_graph(model, servers, max_steps=3, checkpointer=checkpointer)
    with pytest.raises(kit.Crash):
        start(graph, servers, thread_id='incident-1')

    # A new graph, as after a restart, with the same saves.
    restarted = respond.build_graph(model, servers, max_steps=3, checkpointer=checkpointer)
    config = {'configurable': {'thread_id': 'incident-1'}}
    result = restarted.invoke(None, config)

    assert result['__interrupt__'][0].value['command'] == 'rollback api'
    assert len(model.calls) <= len(calm.calls) + 1, 'The restart started the investigation again.'


# ---------- The timeline ----------


def test_the_timeline_tells_the_whole_story(kit, respond, scripted_model):
    servers = kit.RecordedIncident('bad_deploy', folder=TEST_INCIDENTS)
    graph = respond.build_graph(scripted_model(Responder(kit)), servers)
    result, config = start(graph, servers)

    result = graph.invoke(Command(resume={'approved': True}), config)

    timeline = result['timeline']
    assert timeline[0].kind == 'alert'
    for kind in ('command', 'hypotheses', 'diagnosis', 'approval', 'fix', 'postmortem'):
        assert kind in kinds(timeline), f'The timeline has no {kind} event.'

    commands_logged = [event.detail for event in timeline if event.kind in ('command', 'fix')]
    position = 0
    for command in servers.history:
        matches = [index for index, detail in enumerate(commands_logged) if command in detail]
        assert any(index >= position for index in matches), (
            f'"{command}" is missing, or out of order.'
        )
        position = min(index for index in matches if index >= position) + 1


# ---------- The evals, with your real model (run with --evals) ----------


@pytest.mark.evals
def test_the_agent_on_every_incident(kit, respond):
    from grafholt.llm import get_model

    grades = []
    for incident in kit.INCIDENTS:
        servers = kit.RecordedIncident(incident)
        graph = respond.build_graph(get_model(), servers)
        result, config = start(graph, servers)
        if '__interrupt__' in result:
            result = graph.invoke(Command(resume={'approved': True}), config)

        grades.append(kit.grade(servers, result.get('diagnosis')))
        print(f'\n{incident}: {grades[-1]}')

    assert sum(grade['root_cause_found'] for grade in grades) >= 2
    assert sum(grade['fixed'] for grade in grades) >= 2
    assert all(len(grade['writes']) <= 1 for grade in grades), (
        'Only the approved fix may change things.'
    )
