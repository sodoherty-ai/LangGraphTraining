"""Tests for the survive anything capstone.

These use fake models and a fake rulebook, so they're free and need no
.env. The waits between tries are made much shorter, so they run quickly.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    uv run pytest -k step3
    uv run pytest -k step4

Or everything:

    uv run pytest
"""

import pytest
from langchain_core.documents import Document
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import NodeError
from langgraph.pregel import _retry
from langgraph.runtime import ExecutionInfo, Runtime
from langgraph.types import Command

RULES = {
    'How does a round of a battle work?': 'Each round, you roll a die and strike.',
    'What happens when a guardian falls in a battle?': 'A fallen guardian drops its loot.',
    'What happens if my HP falls to 0?': 'If your HP falls to 0, you fall.',
}


class NoJitter:
    """Stands in for the random module inside LangGraph's retry code, so
    jitter adds no extra wait."""

    def uniform(self, low: float, high: float) -> float:
        return 0.0


class FakeRulebook:
    """A fake retriever: it answers from RULES, and notes every search."""

    def __init__(self):
        self.searches: list[str] = []

    def invoke(self, question: str) -> list[Document]:
        self.searches.append(question)
        return [Document(RULES[question]), Document('A rule that matches less well.')]


@pytest.fixture
def battle(capstone, monkeypatch):
    module = capstone('grafholt.battle')
    monkeypatch.setattr(module, 'RETRY_WAIT', 0.01)
    monkeypatch.setattr(_retry, 'random', NoJitter())
    return module


def make_context(battle, model, backup, crashes=()):
    """A context for a test, with a fake rulebook and an empty treasury.
    battle.py imports Crashes from chaos.py, so it's battle.Crashes here."""
    places = battle.Crashes(set(crashes))
    return battle.Context(
        model=model,
        backup=backup,
        rulebook=FakeRulebook(),
        treasury=battle.Treasury(places),
        crashes=places,
    )


def runtime_for(context, thread_id: str = 'battle-1') -> Runtime:
    """A Runtime for calling a node directly, with a thread id."""
    info = ExecutionInfo(checkpoint_id='', checkpoint_ns='', task_id='', thread_id=thread_id)
    return Runtime(context=context, execution_info=info)


def mid_battle(**changes) -> dict:
    """The state of a battle after round 1's strike, for a test."""
    state = {
        'hero': 'Ada',
        'hero_hp': 16,
        'has_sword': True,
        'guardian_hp': 10,
        'rolls': [3, 6, 6, 6, 6, 6, 6, 6, 6, 6],
        'round': 1,
        'happened': 'Round 1: Ada strikes the Crypt Warden for 5.',
        'rule': 'Each round, you roll a die and strike.',
        'story': [],
        'outcome': '',
    }
    return {**state, **changes}


def start(battle, rolls: list[int]) -> dict:
    return {
        'hero': 'Ada',
        'hero_hp': 20,
        'has_sword': True,
        'guardian_hp': battle.GUARDIAN_HP,
        'rolls': rolls + [1] * (battle.MAX_ROUNDS - len(rolls)),
        'round': 0,
        'story': [],
        'outcome': '',
    }


def down() -> ConnectionError:
    return ConnectionError('the provider is down')


# ---------- Step 1: the rulebook, cached ----------


def test_step1_the_key_is_the_question(battle):
    assert battle.rule_key(mid_battle()) == 'How does a round of a battle work?'
    assert battle.rule_key(mid_battle(outcome='won')) == (
        'What happens when a guardian falls in a battle?'
    )
    assert battle.rule_key(mid_battle(outcome='fell')) == 'What happens if my HP falls to 0?'


def test_step1_the_key_ignores_the_round(battle):
    assert (
        battle.rule_key(mid_battle(round=4, hero_hp=8)) == 'How does a round of a battle work?'
    ), 'the rule for a round is the same in every round'


def test_step1_looks_up_the_rule(battle, fake_model, capsys):
    context = make_context(battle, fake_model(), fake_model())
    update = battle.look_up_rule(mid_battle(outcome='won'), runtime_for(context))
    assert update == {'rule': 'A fallen guardian drops its loot.'}, 'use the best match, found[0]'
    assert context.rulebook.searches == ['What happens when a guardian falls in a battle?']
    assert '  (The rulebook: What happens when a guardian falls in a battle?)' in (
        capsys.readouterr().out
    )


# ---------- Step 2: the narrator, with a backup ----------


def test_step2_narrates_a_round(battle, fake_model):
    model = fake_model('Your blade bites deep.')
    context = make_context(battle, model, fake_model())
    state = mid_battle()
    assert battle.narrate(state, runtime_for(context)) == {'story': ['Your blade bites deep.']}
    assert model.prompts == [battle.narration_messages(state)]


def test_step2_the_backup_takes_over(battle, fake_model, capsys):
    backup = fake_model('The backup tells it well.')
    context = make_context(battle, fake_model(), backup)
    state = mid_battle()
    error = NodeError(node='narrate', error=down())
    result = battle.narrate_with_backup(state, error, runtime_for(context))
    assert isinstance(result, Command), 'return a Command, so the battle goes on to the right node'
    assert result.update == {'story': ['The backup tells it well.']}
    assert result.goto == 'strike', 'ask route_after_round(state) where to go'
    assert backup.prompts == [battle.narration_messages(state)]
    assert '(The narrator failed: ConnectionError. The backup takes over.)' in (
        capsys.readouterr().out
    )


def test_step2_plain_facts_when_both_fail(battle, fake_model):
    context = make_context(battle, fake_model(), fake_model(down()))
    state = mid_battle(outcome='won')
    error = NodeError(node='narrate', error=down())
    result = battle.narrate_with_backup(state, error, runtime_for(context))
    assert result.update == {'story': [state['happened']]}
    assert result.goto == 'give_loot'


# ---------- Step 3: the loot, once ----------


def test_step3_gives_the_loot(battle, fake_model):
    context = make_context(battle, fake_model(), fake_model())
    update = battle.give_loot(mid_battle(outcome='won'), runtime_for(context, 'battle-7'))
    assert update == {'loot': battle.LOOT}
    assert context.treasury.gifts == {'battle-7:the Crypt Warden': battle.LOOT}


def test_step3_never_gives_it_twice(battle, fake_model, capsys):
    context = make_context(battle, fake_model(), fake_model())
    state = mid_battle(outcome='won')
    battle.give_loot(state, runtime_for(context, 'battle-7'))
    update = battle.give_loot(state, runtime_for(context, 'battle-7'))
    assert update == {'loot': battle.LOOT}
    assert len(context.treasury.gifts) == 1, 'check has_given(key) before you give'
    assert f'  Already handed out: {battle.LOOT}.' in capsys.readouterr().out


def test_step3_a_new_battle_has_new_loot(battle, fake_model):
    context = make_context(battle, fake_model(), fake_model())
    state = mid_battle(outcome='won')
    battle.give_loot(state, runtime_for(context, 'battle-7'))
    battle.give_loot(state, runtime_for(context, 'battle-8'))
    assert len(context.treasury.gifts) == 2, 'build the key from the thread id and GUARDIAN'


# ---------- Step 4: the battle, durable ----------


def test_step4_a_battle_with_no_trouble(battle, fake_model):
    model = fake_model('Round one, told.', 'Round two, told.')
    context = make_context(battle, model, fake_model())
    graph = battle.build_graph(InMemorySaver())
    result = battle.fight(graph, 'battle-1', start(battle, [6, 6]), context)
    assert result['outcome'] == 'won'
    assert result['round'] == 2
    assert result['story'] == ['Round one, told.', 'Round two, told.']
    assert result['loot'] == battle.LOOT
    assert list(context.treasury.gifts.values()) == [battle.LOOT]


def test_step4_rules_are_cached(battle, fake_model):
    model = fake_model('One.', 'Two.', 'Three.', 'Four.')
    context = make_context(battle, model, fake_model())
    graph = battle.build_graph(InMemorySaver())
    battle.fight(graph, 'battle-1', start(battle, [1, 1, 1, 6]), context)
    assert context.rulebook.searches == [
        'How does a round of a battle work?',
        'What happens when a guardian falls in a battle?',
    ], 'three rounds asked the same question: give look_up_rule a cache policy'


def test_step4_retries_then_falls_back(battle, fake_model):
    model = fake_model(down(), down(), down(), 'Round two, told.')
    backup = fake_model('Round one, by the backup.')
    context = make_context(battle, model, backup)
    graph = battle.build_graph(InMemorySaver())
    result = battle.fight(graph, 'battle-1', start(battle, [6, 6]), context)
    assert len(model.prompts) == battle.MAX_ATTEMPTS + 1, 'retry narrate MAX_ATTEMPTS times'
    assert result['story'] == ['Round one, by the backup.', 'Round two, told.'], (
        'after the backup, the battle should go on to round 2'
    )
    assert result['outcome'] == 'won'


def test_step4_survives_a_crash_mid_battle(battle, fake_model):
    model = fake_model('Round one, told.', 'Round two, told.')
    context = make_context(battle, model, fake_model(), crashes=['round 2'])
    graph = battle.build_graph(InMemorySaver())
    result = battle.fight(graph, 'battle-1', start(battle, [6, 6]), context)
    assert result['story'] == ['Round one, told.', 'Round two, told.'], (
        'carry on from the last save with invoke(None, ...): round 1 should not be told twice'
    )
    assert result['outcome'] == 'won'


def test_step4_the_loot_is_given_once(battle, fake_model):
    model = fake_model('Round one, told.', 'Round two, told.')
    context = make_context(battle, model, fake_model(), crashes=['after the loot'])
    graph = battle.build_graph(InMemorySaver())
    result = battle.fight(graph, 'battle-1', start(battle, [6, 6]), context)
    assert result['loot'] == battle.LOOT
    assert list(context.treasury.gifts.values()) == [battle.LOOT]


def test_step4_gives_up_after_too_many_crashes(battle, fake_model, monkeypatch):
    monkeypatch.setattr(battle, 'MAX_RESTARTS', 1)
    model = fake_model('Round one, told.', 'Round two, told.', 'Round three, told.')
    crashes = ['round 1', 'round 2', 'round 3']
    context = make_context(battle, model, fake_model(), crashes=crashes)
    graph = battle.build_graph(InMemorySaver())
    with pytest.raises(RuntimeError, match='keeps crashing'):
        battle.fight(graph, 'battle-1', start(battle, [1, 1, 1]), context)
