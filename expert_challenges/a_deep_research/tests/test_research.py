"""Acceptance tests for challenge A: the deep research agent.

They use a scripted fake model that answers by the kit's schema you ask
for, so they need no real model. From this challenge's folder:

    uv run pytest                 # your starter/
    uv run pytest --solutions     # the reference solution
    uv run pytest --evals         # also the evals, with your real model
"""

import json
import time
import uuid
from pathlib import Path

import pytest
from langgraph.types import Command

DATA = Path(__file__).resolve().parent.parent / 'data'

# A few short articles written for the tests, so they never change.
TEST_ARTICLES = Path(__file__).resolve().parent / 'articles'

QUESTION = 'Why did the Tacoma Narrows Bridge collapse in 1940?'
PLAN = [
    'What happened to the bridge on 7 November 1940?',
    'What is aeroelastic flutter?',
    'Was resonance to blame?',
]
FOLLOW_UP = 'Who designed the Tay Bridge?'


@pytest.fixture
def kit(challenge):
    return challenge('kit')


@pytest.fixture
def research(challenge):
    return challenge('research')


@pytest.fixture
def evals(challenge):
    return challenge('evals')


class Librarian:
    """Answers like a careful researcher: it cites the articles it was
    shown. It also slips in one claim that cites an article nobody read,
    which your graph must catch. Change what it does by setting its
    attributes in a test."""

    def __init__(self, kit, plan=PLAN):
        self.kit = kit
        self.plan = plan
        self.doc_ids = sorted(kit.RecordedLibrary(TEST_ARTICLES).documents)
        self.reflections = []
        self.draft = None

    def shown(self, text: str) -> list[str]:
        return [doc_id for doc_id in self.doc_ids if doc_id in text]

    def __call__(self, schema: str, text: str):
        kit = self.kit
        if schema == 'Plan':
            return kit.Plan(sub_questions=self.plan)

        if schema == 'ReadingList':
            return kit.ReadingList(doc_ids=self.shown(text)[:2])

        if schema == 'Findings':
            sources = self.shown(text)
            if not sources:
                return kit.Findings(claims=[])

            return kit.Findings(
                claims=[
                    kit.Claim(text=f'The articles answer it ({sources[0]}).', sources=sources[:1]),
                    kit.Claim(text='A blog post says so.', sources=['Some blog post']),
                ]
            )

        if schema == 'Reflection':
            if self.reflections:
                return self.reflections.pop(0)

            return kit.Reflection(gaps=[], contradictions=[], follow_ups=[])

        if schema == 'Draft':
            if self.draft is not None:
                return self.draft

            cited = self.shown(text)
            return kit.Draft(
                title='The fall of Galloping Gertie',
                summary='The bridge fell in the wind in November 1940.',
                sections=[
                    kit.Section(
                        heading='Why',
                        claims=[
                            kit.Claim(text='The wind made the deck flutter.', sources=cited[:1]),
                            kit.Claim(
                                text='A great fire weakened it.', sources=['Great Fire of London']
                            ),
                        ],
                    )
                ],
            )

        raise AssertionError(f'Asked for an unexpected schema: {schema!r}')


def start(graph, question=QUESTION):
    config = {'configurable': {'thread_id': str(uuid.uuid4())}}
    result = graph.invoke({'question': question}, config)
    return result, config


def run_approved(graph, question=QUESTION):
    _result, config = start(graph, question)
    return graph.invoke(Command(resume={'approved': True}), config)


def library_for_tests(kit):
    return kit.RecordedLibrary(TEST_ARTICLES)


def all_claims(report):
    return [claim for section in report.sections for claim in section.claims]


# ---------- The plan ----------


def test_the_plan_waits_for_approval(kit, research, scripted_model):
    model = scripted_model(Librarian(kit))
    graph = research.build_graph(model, library_for_tests(kit))

    result, _config = start(graph)

    assert result['__interrupt__'][0].value['plan'] == PLAN
    assert model.asked_for('Findings') == []


def test_an_edited_plan_is_the_one_researched(kit, research, scripted_model):
    model = scripted_model(Librarian(kit))
    graph = research.build_graph(model, library_for_tests(kit))

    _result, config = start(graph)
    graph.invoke(Command(resume={'plan': [FOLLOW_UP]}), config)

    asked = model.asked_for('Findings')
    assert len(asked) == 1
    assert FOLLOW_UP in asked[0]


# ---------- Researching ----------


def test_researchers_read_what_they_chose(kit, research, scripted_model):
    model = scripted_model(Librarian(kit))
    library = library_for_tests(kit)
    graph = research.build_graph(model, library)

    run_approved(graph)

    assert len(model.asked_for('ReadingList')) == len(PLAN)
    assert len(model.asked_for('Findings')) == len(PLAN)
    assert library.reads, 'Nothing was read from the library.'
    for text in model.asked_for('Findings'):
        assert any(doc_id in text for doc_id in library.reads), 'Show the model the doc_ids.'


def test_researchers_work_in_parallel(kit, research, scripted_model):
    model = scripted_model(Librarian(kit), delay=0.3)
    graph = research.build_graph(model, library_for_tests(kit))
    _result, config = start(graph)

    calls_before = len(model.calls)
    began = time.perf_counter()
    graph.invoke(Command(resume={'approved': True}), config)
    took = time.perf_counter() - began

    # Made one after another, the calls would take this long. Three
    # researchers side by side save at least two researchers' calls.
    one_by_one = (len(model.calls) - calls_before) * 0.3
    assert took < one_by_one - 0.8, (
        f'{took:.1f}s for calls that take {one_by_one:.1f}s one after another: '
        'are the researchers running in parallel?'
    )


# ---------- Citations ----------


def test_every_claim_cites_a_document_that_was_read(kit, research, scripted_model):
    library = library_for_tests(kit)
    graph = research.build_graph(scripted_model(Librarian(kit)), library)

    report = run_approved(graph)['report']

    claims = all_claims(report)
    assert claims, 'The report has no claims.'
    for claim in claims:
        assert claim.sources, f'This claim cites nothing: {claim.text!r}'
        assert set(claim.sources) <= set(library.reads), (
            f'This claim cites unread documents: {claim}'
        )

    assert 'A great fire weakened it.' not in [claim.text for claim in claims]


def test_a_bad_draft_still_gives_a_report(kit, research, scripted_model):
    librarian = Librarian(kit)
    librarian.draft = 'Sorry, I lost my notes.'
    library = library_for_tests(kit)
    graph = research.build_graph(scripted_model(librarian), library)

    report = run_approved(graph)['report']

    claims = all_claims(report)
    assert claims, 'With no usable draft, the findings themselves should be the report.'
    assert all(set(claim.sources) <= set(library.reads) for claim in claims)
    assert 'Some blog post' not in {source for claim in claims for source in claim.sources}


def test_a_failing_library_still_gives_a_report(kit, research, scripted_model):
    class FlakyLibrary(kit.RecordedLibrary):
        """Like the internet on a bad day: one search fails, and so does
        every read of one article."""

        def search(self, query, limit=4):
            if 'resonance' in query.lower():
                raise OSError('The connection timed out.')

            return super().search(query, limit)

        def _fetch(self, doc_id):
            if doc_id == 'Aeroelastic flutter':
                raise OSError('The connection was reset.')

            return super()._fetch(doc_id)

    library = FlakyLibrary(TEST_ARTICLES)
    graph = research.build_graph(scripted_model(Librarian(kit)), library)

    report = run_approved(graph)['report']

    assert all_claims(report), 'One failed search should not lose all the research.'
    assert 'Aeroelastic flutter' not in library.reads


# ---------- Reflection ----------


def test_reflection_sends_researchers_back_out(kit, research, scripted_model):
    librarian = Librarian(kit)
    librarian.reflections = [
        kit.Reflection(
            gaps=['Nothing says how fast the wind was at the worst moment.'],
            contradictions=['One article blames resonance, another says it was flutter.'],
            follow_ups=[FOLLOW_UP],
        )
    ]
    model = scripted_model(librarian)
    graph = research.build_graph(model, library_for_tests(kit))

    report = run_approved(graph)['report']

    assert any(FOLLOW_UP in text for text in model.asked_for('Findings'))
    assert any('resonance' in item for item in report.contradictions)


def test_reflection_stops_after_max_rounds(kit, research, scripted_model):
    librarian = Librarian(kit)
    librarian.reflections = [
        kit.Reflection(gaps=[], contradictions=[], follow_ups=[f'Question {number}?'])
        for number in range(10)
    ]
    model = scripted_model(librarian)
    graph = research.build_graph(model, library_for_tests(kit), max_rounds=2)

    report = run_approved(graph)['report']

    assert len(model.asked_for('Reflection')) <= 2
    assert report.title


# ---------- The budget ----------


def test_no_budget_still_gives_a_report(kit, research, scripted_model):
    model = scripted_model(Librarian(kit))
    graph = research.build_graph(model, library_for_tests(kit), budget_tokens=1)

    report = run_approved(graph)['report']

    assert report.stopped_early
    assert model.asked_for('Findings') == []
    assert model.asked_for('Reflection') == []


def test_half_the_budget_does_less_research(kit, research, scripted_model):
    def research_calls(budget):
        librarian = Librarian(kit)
        librarian.reflections = [
            kit.Reflection(gaps=[], contradictions=[], follow_ups=[f'Question {number}?'])
            for number in range(10)
        ]
        model = scripted_model(librarian)
        graph = research.build_graph(
            model, library_for_tests(kit), budget_tokens=budget, max_rounds=3
        )
        report = run_approved(graph)['report']
        tokens = sum(kit.count_tokens(text) for schema, text in model.calls)
        return report, len(model.asked_for('Findings')), tokens

    full_report, full_calls, full_tokens = research_calls(1_000_000)
    half_report, half_calls, _half_tokens = research_calls(full_tokens // 2)

    assert not full_report.stopped_early
    assert half_report.stopped_early
    assert half_calls < full_calls


# ---------- Your evals ----------


def report_with(kit, *claims, summary=''):
    return kit.ResearchReport(
        question='Q?',
        title='T',
        summary=summary,
        sections=[kit.Section(heading='H', claims=list(claims))],
    )


def test_citation_precision(kit, evals):
    library = library_for_tests(kit)
    library.read('Aeroelastic flutter')
    report = report_with(
        kit,
        kit.Claim(text='Wind can feed a swing.', sources=['Aeroelastic flutter']),
        kit.Claim(text='Unread.', sources=['Tay Bridge disaster']),
        kit.Claim(text='No source.', sources=[]),
        kit.Claim(text='Mixed.', sources=['Aeroelastic flutter', 'Tay Bridge disaster']),
    )

    assert evals.citation_precision(report, library) == pytest.approx(0.25)
    assert evals.citation_precision(report_with(kit), library) == 0


def test_coverage(kit, evals):
    report = report_with(
        kit,
        kit.Claim(text='The wind was about 64 km/h.', sources=['a']),
        kit.Claim(text='The deck began to FLUTTER.', sources=['a']),
        summary='It fell in November 1940.',
    )

    assert evals.coverage(report, [['64'], ['flutter'], ['november'], ['bouch']]) == pytest.approx(
        0.75
    )
    assert evals.coverage(report, [['64', 'flutter']]) == 0


def test_accuracy(kit, evals):
    report = report_with(
        kit,
        kit.Claim(text='An earthquake shook it down.', sources=['a']),
        kit.Claim(text='The wind made it flutter.', sources=['a']),
    )

    assert evals.accuracy(report, [['earthquake']]) == pytest.approx(0.5)
    assert evals.accuracy(report, []) == 1


# ---------- The evals, with your real model (run with --evals) ----------


@pytest.mark.evals
def test_the_agent_on_the_eval_questions(kit, research, evals):
    from grafholt.llm import get_model

    cases = json.loads((DATA / 'eval_questions.json').read_text())
    scores = []
    for case in cases:
        library = kit.RecordedLibrary()
        graph = research.build_graph(get_model(), library)
        report = run_approved(graph, case['question'])['report']
        print('\n' + kit.to_markdown(report, library))
        scores.append(
            (
                evals.citation_precision(report, library),
                evals.coverage(report, case['expected_points']),
                evals.accuracy(report, case['false_statements']),
            )
        )

    precision, cover, correct = (sum(column) / len(scores) for column in zip(*scores))
    print(f'\nCitation precision {precision:.2f}, coverage {cover:.2f}, accuracy {correct:.2f}')
    assert precision == 1
    assert cover >= 0.5
    assert correct >= 0.9
