"""Tests for the modular game capstone.

These use fake models, or none at all, so they're free and need no .env.
Saves and memories stay in memory, so they never touch your own files.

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
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

QUESTION = 'How much is a torch?'


@pytest.fixture
def world(capstone):
    return capstone('lanternfell.world')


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


def make_explorer(**changes) -> dict:
    """An explorer at the North Gate on turn 0. Pass keyword arguments to change any key."""
    explorer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'potion': 1, 'rope': 2},
        'log': ['Ada the Clever sets out from Lanternfell.'],
        'turn': 0,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }
    explorer.update(changes)
    return explorer


def started(world, slot='ada'):
    """The main graph, with a new game for Ada saved in the slot."""
    from lanternfell import memory

    graph = world.build_graph(InMemorySaver(), InMemoryStore())
    memory.new_game(graph, slot, make_explorer(), 'Ada')
    return graph


def context(world, model=None):
    return world.WorldContext(model=model, retriever=ListRetriever(shop_rules()))


def rules_replies(fake_model):
    """A fake model that answers QUESTION from shop_rules(), passing every check."""
    from lanternfell import rules

    yes = rules.Grade(relevant=True)
    verdict = rules.Verdict(supported=True, reason='Rule 2 says so.')
    return fake_model(yes, yes, 'A torch costs 5 gold [2].', verdict)


def asks(question, choices) -> AIMessage:
    """A game master reply that asks the player a question."""
    call = {'name': 'ask_player', 'args': {'question': question, 'choices': choices}, 'id': 'c1'}
    return AIMessage(content='', tool_calls=[call])


def saved(graph, slot='ada') -> dict:
    return graph.get_state({'configurable': {'thread_id': slot}}).values


# ---------- Step 1: who handles it? ----------


def test_step1_a_question_ends_with_a_question_mark(world):
    assert world.is_question('How much is a potion?')
    assert world.is_question('  can I rest twice?  '), 'remove the spaces at either end first'
    assert not world.is_question('go north')
    assert not world.is_question('who goes there? I do.')


def test_step1_route_input(world):
    assert world.route_input({'action': QUESTION}) == 'ask_rules'
    assert world.route_input({'action': 'go north'}) == 'play_turn'


# ---------- Step 2: the rules expert, called from a node ----------


def test_step2_without_a_model_shows_the_rules(world):
    ctx = context(world)
    update = world.ask_rules({'action': QUESTION}, Runtime(context=ctx))
    assert ctx.retriever.searches == [QUESTION], 'search the rulebook for the question'
    assert update == {
        'reply': 'The rules that match best:\n'
        '  (The shop, rule 1) The shop sells torches.\n'
        '  (The shop, rule 2) A torch costs 5 gold.'
    }


def test_step2_with_a_model_asks_the_rules_expert(world, fake_model):
    model = rules_replies(fake_model)
    update = world.ask_rules({'action': QUESTION}, Runtime(context=context(world, model)))
    assert update == {'reply': 'Rules expert: A torch costs 5 gold [2].\n  See The shop, rule 2'}
    assert len(model.prompts) == 4, 'invoke rules.build_graph() with the model, in rules.Context'


# ---------- Step 3: the main graph ----------


def test_step3_play_turn_is_a_subgraph(world):
    nodes = set(started(world).get_graph(xray=True).nodes)
    assert {'ask_rules', 'play_turn:play_turn'} <= nodes, (
        "add build_turn_graph() as a node named 'play_turn', and add ask_rules"
    )


def test_step3_a_turn_goes_to_the_game(world):
    graph = started(world)
    result = graph.invoke(
        {'action': 'go north'}, {'configurable': {'thread_id': 'ada'}}, context=context(world)
    )
    assert result['explorer']['turn'] == 1


def test_step3_a_question_goes_to_the_rules_expert(world):
    graph = started(world)
    result = graph.invoke(
        {'action': QUESTION}, {'configurable': {'thread_id': 'ada'}}, context=context(world)
    )
    assert result['reply'].startswith('The rules that match best:')
    assert result['explorer'] == make_explorer(), "asking about the rules isn't a turn"


def test_step3_undo_still_works(world):
    from lanternfell import saves

    graph = started(world)
    graph.invoke(
        {'action': 'go north'}, {'configurable': {'thread_id': 'ada'}}, context=context(world)
    )
    assert saves.undo(graph, 'ada') == saves.BACK_IN_TIME
    assert saves.load_game(graph, 'ada')['turn'] == 0


def test_step3_questions_from_the_game_master_still_work(world, fake_model):
    from lanternfell import choices

    graph = started(world)
    model = fake_model(asks('Which way?', ['north', 'east']), 'You head north.')
    result = graph.invoke(
        {'action': 'explore'}, {'configurable': {'thread_id': 'ada'}}, context=context(world, model)
    )
    assert '__interrupt__' in result, 'a question inside play_turn pauses the main graph'
    assert choices.waiting_question(graph, 'ada')['question'] == 'Which way?'
    assert choices.answer(graph, 'ada', 'north', model) == 'You head north.'


# ---------- Step 4: play, with the rules expert's progress ----------


def test_step4_play_a_turn(world):
    graph = started(world)
    reply = world.play(graph, 'ada', 'go north', context(world))
    assert reply, 'return the reply'
    assert reply == saved(graph)['reply']
    assert saved(graph)['explorer']['turn'] == 1


def test_step4_a_question_shows_progress(world, fake_model, capsys):
    from lanternfell import rules

    reply = world.play(started(world), 'ada', QUESTION, context(world, rules_replies(fake_model)))
    assert reply == 'Rules expert: A torch costs 5 gold [2].\n  See The shop, rule 2'
    printed = capsys.readouterr().out
    assert f'  {rules.PROGRESS["retrieve"]}' in printed, (
        "stream with subgraphs=True, and print the rules expert's progress"
    )
    assert f'  {rules.PROGRESS["check"]}' in printed


def test_step4_a_turn_shows_no_rules_progress(world, fake_model, capsys):
    from lanternfell import rules

    model = fake_model('You walk north.')
    world.play(started(world), 'ada', 'go north', context(world, model))
    printed = capsys.readouterr().out
    assert not any(step in printed for step in rules.PROGRESS.values()), (
        'only print progress for parts from inside ask_rules'
    )


def test_step4_a_question_from_the_game_master(world, fake_model):
    from lanternfell import choices

    graph = started(world)
    model = fake_model(asks('Which way?', ['north', 'east']), 'You head north.')
    shown = world.play(graph, 'ada', 'explore', context(world, model))
    assert shown == choices.show_question(choices.waiting_question(graph, 'ada')), (
        "when the main graph's part has '__interrupt__', return show_question() of it"
    )
