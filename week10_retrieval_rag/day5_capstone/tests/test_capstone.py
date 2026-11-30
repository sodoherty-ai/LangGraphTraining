"""Tests for the rules expert capstone.

These use fake models and the built-in 'words' embedder, so they're
free, need no .env, and give the same results every time.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    uv run pytest -k step3

Or everything:

    uv run pytest
"""

import pytest
from langchain_core.documents import Document
from langgraph.runtime import Runtime

from lanternfell.embeddings import WordEmbeddings

BOOK = """# A tiny rulebook

## The shop

The shop sells torches.

A torch costs 5 gold.

## Resting

Rest to get 2 HP back.
"""


@pytest.fixture
def rules(capstone):
    return capstone('lanternfell.rules')


class ListRetriever:
    """Stands in for a retriever: always finds the same rules, and
    remembers every search it was given."""

    def __init__(self, documents):
        self.documents = documents
        self.searches = []

    def invoke(self, search):
        self.searches.append(search)
        return self.documents


def shop_rules():
    return [
        Document('The shop sells torches.', metadata={'section': 'The shop', 'rule': 1}),
        Document('A torch costs 5 gold.', metadata={'section': 'The shop', 'rule': 2}),
    ]


def run_graph(rules, fake_model, *replies):
    """Run the whole graph on one question, with these fake replies."""
    model = fake_model(*replies)
    retriever = ListRetriever(shop_rules())
    result = rules.build_graph().invoke(
        {'question': 'How much is a torch?'}, context=rules.Context(model, retriever)
    )
    return result, model, retriever


# ---------- Step 1: the rulebook, in chunks ----------


def test_step1_one_chunk_per_paragraph(rules):
    chunks = rules.split_rulebook(BOOK)
    assert [chunk.page_content for chunk in chunks] == [
        'The shop sells torches.',
        'A torch costs 5 gold.',
        'Rest to get 2 HP back.',
    ], 'one Document per paragraph, with no Documents for headings'


def test_step1_sections_and_rule_numbers(rules):
    chunks = rules.split_rulebook(BOOK)
    assert [chunk.metadata for chunk in chunks] == [
        {'section': 'The shop', 'rule': 1},
        {'section': 'The shop', 'rule': 2},
        {'section': 'Resting', 'rule': 1},
    ], 'the rule number starts again at 1 under each heading'
    assert rules.label(chunks[1]) == 'The shop, rule 2'


def test_step1_the_real_rulebook(rules):
    retriever = rules.open_rulebook(WordEmbeddings())
    found = retriever.invoke('How much does a potion cost in the shop?')
    assert rules.label(found[0]) == 'The shop, rule 1'
    assert '12 gold' in found[0].page_content


# ---------- Step 2: grading the rules ----------


def test_step2_keeps_only_the_rules_that_help(rules, fake_model):
    model = fake_model(rules.Grade(relevant=False), rules.Grade(relevant=True))
    state = {'question': 'How much is a torch?', 'documents': shop_rules()}
    update = rules.grade(state, Runtime(context=rules.Context(model, None)))
    assert 'documents' in update, "return the rules you kept under 'documents'"
    assert [rule.page_content for rule in update['documents']] == ['A torch costs 5 gold.']
    system, asked = model.prompts[1]
    assert system.text == rules.GRADE_PROMPT
    assert asked.text == 'Question: How much is a torch?\n\n<rule>\nA torch costs 5 gold.\n</rule>'


def test_step2_a_reply_that_isnt_a_grade_is_left_out(rules, fake_model):
    model = fake_model('Yes, very helpful!', rules.Grade(relevant=True))
    state = {'question': 'How much is a torch?', 'documents': shop_rules()}
    update = rules.grade(state, Runtime(context=rules.Context(model, None)))
    assert [rule.page_content for rule in update['documents']] == ['A torch costs 5 gold.']


def test_step2_nothing_helps_so_it_searches_again(rules, fake_model):
    no = rules.Grade(relevant=False)
    result, model, retriever = run_graph(rules, fake_model, no, no, 'torch price', no, no)
    assert retriever.searches == ['How much is a torch?', 'torch price']
    assert result['answer'] == rules.GIVE_UP
    assert result['cited'] == []


# ---------- Step 3: checking the answer ----------


def check(rules, answer, fake_model, *replies):
    model = fake_model(*replies)
    state = {'question': 'How much is a torch?', 'documents': shop_rules(), 'answer': answer}
    return rules.check(state, Runtime(context=rules.Context(model, None))), model


def test_step3_a_supported_answer_passes(rules, fake_model):
    verdict = rules.Verdict(supported=True, reason='Rule 2 says so.')
    update, model = check(rules, 'A torch costs 5 gold [2].', fake_model, verdict)
    assert update == {'problems': []}
    system, asked = model.prompts[0]
    assert system.text == rules.CHECK_PROMPT
    assert asked.text == (
        f'{rules.sources_block(shop_rules())}\n\n<answer>\nA torch costs 5 gold [2].\n</answer>'
    )


def test_step3_a_made_up_rule_fails(rules, fake_model):
    verdict = rules.Verdict(supported=False, reason='No rule gives a discount.')
    update, model = check(rules, 'Torches are half price on Sundays [2].', fake_model, verdict)
    assert update == {'problems': ['Not in the rules: No rule gives a discount.']}


def test_step3_a_reply_that_isnt_a_verdict_fails(rules, fake_model):
    update, model = check(rules, 'A torch costs 5 gold [2].', fake_model, 'Seems fine.')
    assert update == {'problems': ['The answer could not be checked.']}


def test_step3_bad_citations_skip_the_model(rules, fake_model):
    update, model = check(rules, 'A torch costs 5 gold.', fake_model)
    assert update == {'problems': ['The answer cites no rules.']}
    assert model.prompts == [], "don't call the model when check_citations finds problems"


def test_step3_i_dont_know_passes(rules, fake_model):
    update, model = check(rules, "I don't know.", fake_model)
    assert update == {'problems': []}


def test_step3_the_whole_graph(rules, fake_model):
    yes = rules.Grade(relevant=True)
    result, model, retriever = run_graph(
        rules,
        fake_model,
        yes,
        yes,
        'Torches are free [3].',
        'A torch costs 5 gold [2], in the shop [1].',
        rules.Verdict(supported=True, reason='Rules 1 and 2.'),
    )
    assert result['answer'] == 'A torch costs 5 gold [2], in the shop [1].'
    assert result['cited'] == ['The shop, rule 2', 'The shop, rule 1']
    assert 'Your last answer was rejected: There is no rule [3].' in model.prompts[3][0].text


def test_step3_gives_up_rather_than_make_up_a_rule(rules, fake_model):
    yes = rules.Grade(relevant=True)
    no = rules.Verdict(supported=False, reason='Not in the rules.')
    result, model, retriever = run_graph(
        rules, fake_model, yes, yes, 'Free on Sundays [1].', no, 'Half price [2].', no
    )
    assert result['answer'] == rules.GIVE_UP
    assert result['cited'] == []


# ---------- Done for you, and still working ----------


def test_ask_shows_each_step(rules, fake_model, capsys):
    yes = rules.Grade(relevant=True)
    model = fake_model(
        yes, yes, 'A torch costs 5 gold [2].', rules.Verdict(supported=True, reason='Rule 2.')
    )
    result = rules.ask(
        rules.build_graph(), rules.Context(model, ListRetriever(shop_rules())), 'Torch price?'
    )
    assert result['cited'] == ['The shop, rule 2']
    assert rules.PROGRESS['check'] in capsys.readouterr().out
