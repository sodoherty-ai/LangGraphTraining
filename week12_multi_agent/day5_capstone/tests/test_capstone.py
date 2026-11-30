"""Tests for the Lantern Inn capstone.

These use fake models, or none at all, so they're free and need no .env.
Saves and memories stay in memory, so they never touch your own files.
One fake model plays every part: the director and the regulars take its
replies in turn.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    uv run pytest -k step3
    uv run pytest -k step4

Or everything:

    uv run pytest
"""

import pytest
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore


@pytest.fixture
def cast(capstone):
    return capstone('grafholt.cast')


@pytest.fixture
def world(capstone):
    return capstone('grafholt.world')


def make_explorer(**changes) -> dict:
    """An explorer at the North Gate on turn 0. Pass keyword arguments to change any key."""
    explorer = {
        'hp': 20,
        'gold': 30,
        'inventory': {'potion': 1, 'rope': 2},
        'log': ['Ada the Clever sets out from Grafholt.'],
        'turn': 0,
        'room': 'gate',
        'status': 'exploring',
        'found': [],
    }
    explorer.update(changes)
    return explorer


def steps(messages) -> list[str]:
    """One short line per message, after the first."""
    lines = []
    for message in messages[1:]:
        if message.type == 'tool':
            lines.append(f'tool: {message.text}')
        elif message.tool_calls:
            lines.append(f'{message.name} calls {message.tool_calls[0]["name"]}')
        else:
            lines.append(f'{message.name}: {message.text}')

    return lines


def visit(cast_graph):
    """A parent graph that calls the cast from a node, like world.py's
    talk, with a checkpointer. Returns a function that says words in a
    slot and returns the cast's messages."""

    class VisitState(MessagesState):
        pass

    def call_cast(state):
        result = cast_graph.invoke({'messages': [state['messages'][-1]]})
        return {'messages': result['messages'][-1:]}

    builder = StateGraph(VisitState)
    builder.add_node('call_cast', call_cast)
    builder.add_edge(START, 'call_cast')
    builder.add_edge('call_cast', END)
    graph = builder.compile(checkpointer=InMemorySaver())

    def say(words, slot='ada'):
        config = {'configurable': {'thread_id': slot}}
        return graph.invoke({'messages': [HumanMessage(words)]}, config)

    return say


def started(world, slot='ada'):
    """The main graph, with a new game for Ada saved in the slot."""
    from grafholt import memory

    graph = world.build_graph(InMemorySaver(), InMemoryStore())
    memory.new_game(graph, slot, make_explorer(), 'Ada')
    return graph


def saved(graph, slot='ada') -> dict:
    return graph.get_state({'configurable': {'thread_id': slot}}).values


# ---------- Step 1: handing off ----------


def test_step1_the_handoff_tool(cast):
    handoff = cast.make_handoff('brin')
    assert handoff.name == 'transfer_to_brin'
    assert handoff.description == f'Hand the conversation to {cast.CAST["brin"]["about"]}.'
    assert handoff.args == {}, 'the only argument is runtime, which the model never sees'


def two_regulars(cast, model):
    """Marta, who can hand off to Brin, and Brin, in a small graph of their own."""
    marta = create_agent(model, [cast.make_handoff('brin')], name='marta')
    brin = create_agent(model, [cast.make_handoff('marta')], name='brin')
    builder = StateGraph(MessagesState)
    builder.add_node('marta', marta, destinations=('brin',))
    builder.add_node('brin', brin, destinations=('marta',))
    builder.add_edge(START, 'marta')
    builder.add_edge('marta', END)
    builder.add_edge('brin', END)
    return builder.compile()


def test_step1_a_handoff(cast, fake_model, tool_call):
    model = fake_model(tool_call('transfer_to_brin'), 'Mind the Crypt.')
    result = two_regulars(cast, model).invoke({'messages': [HumanMessage('Is the road safe?')]})
    assert steps(result['messages']) == [
        'marta calls transfer_to_brin',
        'tool: Brin takes over. You are Brin now: answer the player yourself, in character.',
        'brin: Mind the Crypt.',
    ], "include Marta's own tool call in the update, then the ToolMessage"
    assert result['messages'][2].name == 'transfer_to_brin', 'name the ToolMessage after the tool'


def test_step1_handoffs_are_capped(cast, fake_model, tool_call):
    model = fake_model(
        tool_call('transfer_to_brin'),
        tool_call('transfer_to_marta'),
        tool_call('transfer_to_brin'),
        'Fine, I will tell you.',
    )
    result = two_regulars(cast, model).invoke({'messages': [HumanMessage('Is the road safe?')]})
    assert steps(result['messages'])[-2:] == [
        'tool: No more handing on. Answer the player yourself.',
        'marta: Fine, I will tell you.',
    ], 'after MAX_HANDOFFS, return the string instead of a Command'


# ---------- Step 2: the director ----------


def test_step2_the_director_chooses(cast, fake_model):
    model = fake_model(cast.Speaker(speaker='wren'))
    director = cast.make_director(model)
    command = director({'messages': [HumanMessage('Ada says: Sing me a song!')]})
    assert command.goto == 'wren', 'return Command(goto=speaker)'
    assert not command.update, 'the director only chooses: it adds nothing'
    assert [m.text for m in model.prompts[0]] == [cast.DIRECTOR_PROMPT, 'Ada says: Sing me a song!']


def test_step2_speaking_to_someone_by_name(cast, fake_model):
    model = fake_model()
    director = cast.make_director(model)
    command = director({'messages': [HumanMessage('Ada says: Brin, is the road safe?')]})
    assert command.goto == 'brin'
    assert model.prompts == [], 'use spoken_to() first: a name needs no model call'


def test_step2_a_bad_reply_goes_to_marta(cast, fake_model):
    director = cast.make_director(fake_model('Hmm, let me see.'))
    command = director({'messages': [HumanMessage('Ada says: Hello?')]})
    assert command.goto == 'marta', "when parsed is None, fall back to 'marta'"


# ---------- Step 3: the cast ----------


def test_step3_the_nodes(cast, fake_model):
    graph = cast.build_cast(fake_model())
    nodes = graph.builder.nodes
    assert set(nodes) == {'director', 'marta', 'brin', 'wren'}
    assert set(nodes['marta'].ends) == {'brin', 'wren'}, 'destinations= names the other two'
    assert set(nodes['wren'].ends) == {'marta', 'brin'}


def test_step3_a_scene(cast, fake_model, tool_call):
    model = fake_model(
        cast.Speaker(speaker='wren'),
        tool_call('transfer_to_brin'),
        'The Crypt takes 6 HP. Find the key first.',
    )
    say = visit(cast.build_cast(model))
    result = say('Ada says: How do I get into the Watchtower?')
    assert result['messages'][-1].text == 'The Crypt takes 6 HP. Find the key first.'
    assert model.prompts[1][0].text == cast.WREN_PROMPT, "each regular's agent has its own prompt"
    assert model.tool_names == ['transfer_to_marta', 'transfer_to_wren'], (
        'Brin can hand off to the other two'
    )


def test_step3_the_regulars_remember(cast, fake_model):
    model = fake_model(
        cast.Speaker(speaker='marta'),
        'Welcome, Ada!',
        cast.Speaker(speaker='marta'),
        'Stew is on the fire.',
    )
    say = visit(cast.build_cast(model))
    say('Ada says: Hello!')
    say('Ada says: Anything to eat?')
    second_director = [m.text for m in model.prompts[2]]
    assert second_director == [
        cast.DIRECTOR_PROMPT,
        'Ada says: Hello!',
        'Welcome, Ada!',
        'Ada says: Anything to eat?',
    ], 'compile with checkpointer=True, so the cast keeps its conversation'


def test_step3_each_slot_is_its_own_inn(cast, fake_model):
    model = fake_model(
        cast.Speaker(speaker='marta'),
        'Welcome, Ada!',
        cast.Speaker(speaker='marta'),
        'Welcome, Bram!',
    )
    say = visit(cast.build_cast(model))
    say('Ada says: Hello!', slot='ada')
    say('Bram says: Hello!', slot='bram')
    assert [m.text for m in model.prompts[2]] == [cast.DIRECTOR_PROMPT, 'Bram says: Hello!']


# ---------- Step 4: talking, from the game ----------


def test_step4_is_talk(cast):
    assert cast.is_talk('say Hello, Marta!')
    assert cast.is_talk('  SAY hello  '), 'remove the spaces at either end, and ignore case'
    assert not cast.is_talk('go north')
    assert not cast.is_talk('sayonara')


def test_step4_scene(cast):
    call = {'name': 'transfer_to_brin', 'args': {}, 'id': 'c1'}
    messages = [
        HumanMessage('Ada says: Hello!'),
        AIMessage('Welcome!', name='marta'),
        HumanMessage('Ada says: Is the road safe?'),
        AIMessage('', tool_calls=[call], name='marta'),
        ToolMessage('Brin takes over.', tool_call_id='c1', name='transfer_to_brin'),
        AIMessage('No.', name='brin'),
    ]
    assert cast.scene(messages) == 'Brin: No.'


def test_step4_talk_away_from_the_inn(cast):
    state = {'action': 'say Hello', 'hero': 'Ada', 'explorer': make_explorer(room='wood')}
    assert cast.talk(state, Runtime(context=cast.Context())) == {'reply': cast.NOT_HERE}


def test_step4_talk_without_a_model(cast):
    state = {'action': 'say Hello', 'hero': 'Ada', 'explorer': make_explorer()}
    assert cast.talk(state, Runtime(context=cast.Context())) == {'reply': cast.NO_MODEL}


def test_step4_route_input(world):
    assert world.route_input({'action': 'say Hello, Marta!'}) == 'talk'
    assert world.route_input({'action': 'say Is the road safe?'}) == 'talk', 'check for talk first'
    assert world.route_input({'action': 'How much is a torch?'}) == 'ask_rules'
    assert world.route_input({'action': 'go north'}) == 'play_turn'


def test_step4_talk_in_the_game(world, fake_model, tool_call):
    model = fake_model(
        world.cast.Speaker(speaker='marta'),
        tool_call('transfer_to_brin'),
        'Stay out of the Crypt without the key.',
    )
    graph = started(world)
    reply = world.play(graph, 'ada', 'say Is the road north safe?', world.WorldContext(model=model))
    assert reply == 'Brin: Stay out of the Crypt without the key.', (
        'add cast.talk as a node, and route to it from START'
    )
    assert model.prompts[0][-1].text == 'Ada says: Is the road north safe?'
    assert saved(graph)['explorer'] == make_explorer(), "talking isn't a turn"


def test_step4_the_inn_remembers_between_turns(world, fake_model):
    model = fake_model(
        world.cast.Speaker(speaker='wren'),
        'Tell me your tale!',
        world.cast.Speaker(speaker='wren'),
        'A song about you, then.',
    )
    graph = started(world)
    context = world.WorldContext(model=model)
    world.play(graph, 'ada', 'say Hello, bard.', context)
    reply = world.play(graph, 'ada', 'say I am off to the Watchtower.', context)
    assert reply == 'Wren: A song about you, then.'
    assert [m.text for m in model.prompts[3]][1:] == [
        'Ada says: Hello, bard.',
        'Tell me your tale!',
        'Ada says: I am off to the Watchtower.',
    ]


def test_step4_undo_still_works(world, fake_model):
    from grafholt import saves

    model = fake_model(world.cast.Speaker(speaker='marta'), 'Safe travels!')
    graph = started(world)
    world.play(graph, 'ada', 'say Goodbye!', world.WorldContext(model=model))

    # Without a model, go north is week 3's plain command.
    graph.invoke({'action': 'go north'}, saves.slot_config('ada'), context=world.WorldContext())
    assert saves.undo(graph, 'ada') == saves.BACK_IN_TIME
    assert saves.load_game(graph, 'ada')['turn'] == 0
