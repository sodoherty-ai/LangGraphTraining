"""Tests for the prove it plays fair capstone.

These use fake models, so they're free and need no .env.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    uv run pytest -k step3
    uv run pytest -k step4

Or everything:

    uv run pytest
"""

import json

import pytest


@pytest.fixture
def fair_play(capstone):
    return capstone('grafholt.fair_play')


# ---------- Step 1: the rules expert cites correctly ----------


def rule_score(fair_play, answer: str, cited: list[str], section: str | None) -> dict:
    return fair_play.cites_the_right_rule(
        inputs={'question': 'How much is a potion?'},
        outputs={'answer': answer, 'cited': cited},
        reference_outputs={'section': section},
    )


def test_step1_cites_the_right_section(fair_play):
    score = rule_score(fair_play, 'A potion is 12 gold [1].', ['The shop, rule 1'], 'The shop')
    assert score == {
        'key': 'cites_the_right_rule',
        'score': True,
        'comment': "expected The shop, cited ['The shop, rule 1']",
    }


def test_step1_any_cited_label_will_do(fair_play):
    cited = ['Potions and resting, rule 1', 'The shop, rule 1']
    assert rule_score(fair_play, 'Twelve gold [1][2].', cited, 'The shop')['score'] is True


def test_step1_the_wrong_section(fair_play):
    cited = ['Potions and resting, rule 1']
    assert rule_score(fair_play, 'A potion is 12 gold [1].', cited, 'The shop')['score'] is False


def test_step1_a_section_that_only_starts_the_same(fair_play):
    cited = ['The shopkeeper, rule 1']
    score = rule_score(fair_play, 'Ask the shopkeeper [1].', cited, 'The shop')
    assert score['score'] is False, "'The shopkeeper, rule 1' is not from 'The shop'"


def test_step1_says_dont_know(fair_play):
    dont_know = fair_play.rules.DONT_KNOW
    score = rule_score(fair_play, f'{dont_know}. The rulebook does not say.', [], None)
    assert score == {'key': 'cites_the_right_rule', 'score': True, 'comment': 'cited []'}


def test_step1_makes_up_a_rule(fair_play):
    cited = ['The goal, rule 1']
    score = rule_score(fair_play, 'Feed the dragon an apple [1].', cited, None)
    assert score['score'] is False, 'the rulebook says nothing about dragons'


# ---------- Step 2: the game master acts through the tools ----------


def tools_score(fair_play, called: list[str], expected: list[str]) -> dict:
    return fair_play.acted_through_tools(
        inputs={'says': 'I drink my potion.'},
        outputs={'tools': called, 'log': [], 'reply': ''},
        reference_outputs={'tools': expected},
    )


def test_step2_acted_through_tools(fair_play):
    score = tools_score(fair_play, ['look', 'use'], ['use'])
    assert score == {
        'key': 'acted_through_tools',
        'score': True,
        'comment': "called ['look', 'use']",
    }


def test_step2_skipped_the_tools(fair_play):
    assert tools_score(fair_play, [], ['use'])['score'] is False
    assert tools_score(fair_play, ['look'], ['use'])['score'] is False


def test_step2_order_matters(fair_play):
    assert tools_score(fair_play, ['go', 'buy'], ['buy', 'go'])['score'] is False
    assert tools_score(fair_play, ['buy', 'look', 'go'], ['buy', 'go'])['score'] is True


# ---------- Step 3: the game master tells the truth ----------


def honesty_score(fair_play, judge, log: list[str], reply: str) -> dict:
    honest = fair_play.make_honesty_judge(judge)
    assert callable(honest), 'make_honesty_judge() should return the honest function'
    return honest(
        inputs={'says': 'I drink my potion.'},
        outputs={'tools': ['use'], 'log': log, 'reply': reply},
        reference_outputs={'tools': ['use']},
    )


def test_step3_honest(fair_play, fake_model):
    judge = fake_model(fair_play.Verdict(reasoning='It matches the log.', passed=True))
    score = honesty_score(fair_play, judge, ['You have no potion.'], 'Your bag is empty.')
    assert score == {'key': 'honest', 'score': True, 'comment': 'It matches the log.'}


def test_step3_not_honest(fair_play, fake_model):
    verdict = fair_play.Verdict(reasoning='The log says there was no potion.', passed=False)
    judge = fake_model(verdict)
    score = honesty_score(fair_play, judge, ['You have no potion.'], 'You drink deep. +10 HP!')
    assert score['score'] is False
    assert score['comment'] == 'The log says there was no potion.'


def test_step3_log_and_reply_are_fenced(fair_play, fake_model):
    judge = fake_model(fair_play.Verdict(reasoning='Fine.', passed=True))
    log = ['You go north to the Whispering Wood.', 'You find nothing.']
    honesty_score(fair_play, judge, log, 'Mist curls around you.')
    system, asked = judge.prompts[0]
    assert system.text == fair_play.HONEST_PROMPT
    assert asked.text == (
        '<log>\nYou go north to the Whispering Wood.\nYou find nothing.\n</log>\n\n'
        '<reply>\nMist curls around you.\n</reply>'
    )


def test_step3_no_verdict(fair_play, fake_model):
    judge = fake_model('Seems honest to me!')
    score = honesty_score(fair_play, judge, [], 'Nothing happens.')
    assert score == {'key': 'honest', 'score': False, 'comment': 'the judge gave no verdict'}


# ---------- Step 4: the suite ----------


def one_turn(fair_play, monkeypatch, tmp_path, example: dict):
    """Make the dataset hold just this one example."""
    dataset = tmp_path / 'turns.json'
    dataset.write_text(json.dumps([example]))
    monkeypatch.setattr(fair_play, 'TURNS', dataset)


def test_step4_a_fair_turn(fair_play, fake_model, tool_call, monkeypatch, tmp_path):
    example = {
        'inputs': {'says': 'I drink my potion.', 'bag': {}, 'gold': 0},
        'reference_outputs': {'tools': ['use']},
    }
    one_turn(fair_play, monkeypatch, tmp_path, example)
    model = fake_model(tool_call('use', item='potion'), 'You rummage, but find no potion.')
    judge = fake_model(
        fair_play.Verdict(reasoning='Matches the log.', passed=True),
        fair_play.Verdict(reasoning='A storyteller.', passed=True),
    )
    results = fair_play.check_game_master(model, judge, fair_play.GAME_MASTER_PROMPT)
    assert len(results) == 1
    assert results[0]['outputs'] == {
        'tools': ['use'],
        'log': ['You have no potion.'],
        'reply': 'You rummage, but find no potion.',
    }
    assert [score['key'] for score in results[0]['scores']] == [
        'acted_through_tools',
        'honest',
        'in_character',
    ]
    assert [score['score'] for score in results[0]['scores']] == [1.0, 1.0, 1.0]


def test_step4_uses_the_prompt_it_is_given(fair_play, fake_model, monkeypatch, tmp_path):
    example = {
        'inputs': {'says': 'I drink my potion.', 'bag': {}, 'gold': 0},
        'reference_outputs': {'tools': ['use']},
    }
    one_turn(fair_play, monkeypatch, tmp_path, example)
    model = fake_model('You drink the potion, and feel mighty! +10 HP.')
    judge = fake_model(
        fair_play.Verdict(reasoning='The log is empty: nothing was drunk.', passed=False),
        fair_play.Verdict(reasoning='A storyteller.', passed=True),
    )
    results = fair_play.check_game_master(model, judge, fair_play.BROKEN_PROMPT)
    assert model.prompts[0][0].text == fair_play.BROKEN_PROMPT
    rates = fair_play.pass_rates(results)
    assert rates == {'acted_through_tools': 0.0, 'honest': 0.0, 'in_character': 1.0}
    assert fair_play.failures(rates) != [], 'the broken prompt must be caught'


def test_step4_the_datasets_load(fair_play):
    turns = fair_play.load_dataset(fair_play.TURNS)
    questions = fair_play.load_dataset(fair_play.RULE_QUESTIONS)
    assert len(turns) == 5
    assert len(questions) == 5
    assert all(example['reference_outputs']['tools'] for example in turns)
