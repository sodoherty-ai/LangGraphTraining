"""Week 9 capstone: live narration. (Reference solution)

Lanternfell goes on the web. The game master's words type themselves out
in the page as they're written, the page says what the game master is
doing while you wait, and week 7's questions come up as buttons.

The turn graph is week 8's, with the same saves and memories:

    START -> play_turn -> END

Inside play_turn, the game master has one new node, announce, which runs
just before its tools:

    START -> game_master -> announce -> tools -> game_master ... -> END

Check your work, from week09_streaming_and_async/day5_capstone:
    uv run pytest

Play it, from the top of the repo, then open http://127.0.0.1:8000:
    uv run -m lanternfell.live
"""

from collections.abc import Iterator
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.types import Command, RetryPolicy

from lanternfell import game_master
from lanternfell.adventure import start_adventure
from lanternfell.character import create_hero
from lanternfell.choices import waiting_question
from lanternfell.explore import MAP, Explorer, start_exploring
from lanternfell.explore import take_turn as explore_turn
from lanternfell.game_master import GameState
from lanternfell.llm import get_model
from lanternfell.memory import (
    MEMORY_TOOLS,
    MemoryContext,
    MemoryState,
    greet,
    new_game,
    open_memories,
    remember_ending,
    remembering_game_master,
    story_so_far,
    update_story,
)
from lanternfell.saves import Context, load_game, open_saves, slot_config, undo

# What the page shows while each tool is played.
PROGRESS = {
    'look': 'The game master looks around...',
    'go': 'The game master checks the path ahead...',
    'search': 'The game master is rolling dice...',
    'buy': 'The game master counts your coins...',
    'use': 'The game master rummages in your bag...',
    'rest': 'The game master lets the fire burn low...',
    'ask_player': 'The game master has a question for you...',
    'remember_this': 'The game master makes a note...',
}
THINKING = 'The game master is thinking...'
CLASSES = ['warrior', 'mage', 'rogue']
PAGE_FILE = Path(__file__).with_name('page.html')


# ---------- Step 1: say what's happening ----------


def announce(state: GameState, runtime: Runtime[MemoryContext]) -> dict:
    """Step 1. A node that runs just before the tools, and tells the
    player what the game master is about to do.

    The last message in state['messages'] is the game master's reply,
    with its .tool_calls. For each call, send PROGRESS[name] with
    runtime.stream_writer(), where name is call['name']. If the name
    isn't in PROGRESS, send THINKING. Return {}: the state doesn't change."""
    for call in state['messages'][-1].tool_calls:
        runtime.stream_writer(PROGRESS.get(call['name'], THINKING))

    return {}


# ---------- Done for you: the game master, with announce ----------


def build_live_game_master(store: BaseStore) -> CompiledStateGraph:
    """Done for you. Week 8's game master, with announce before the tools.

    tools_condition sends the game master's reply to 'tools' when it
    calls one. The third argument, a path map, sends it to announce instead."""
    builder = StateGraph(GameState, context_schema=MemoryContext)
    retry = RetryPolicy(max_attempts=3, initial_interval=0.1)
    builder.add_node('game_master', remembering_game_master, retry_policy=retry)
    builder.add_node(announce)
    builder.add_node('tools', ToolNode(MEMORY_TOOLS))
    builder.add_edge(START, 'game_master')
    builder.add_conditional_edges('game_master', tools_condition, {'tools': 'announce', END: END})
    builder.add_edge('announce', 'tools')
    builder.add_edge('tools', 'game_master')
    return builder.compile(store=store)


def take_turn(
    explorer: Explorer, text: str, context: MemoryContext, store: BaseStore
) -> tuple[Explorer, str]:
    """Done for you. Week 8's take_turn, with the live game master.

    It only invokes the game master. Nothing is printed: the words and
    the progress reach the page through the turn graph's stream."""
    start = {'explorer': explorer, 'messages': [HumanMessage(text)]}
    config = {'recursion_limit': game_master.RECURSION_LIMIT}
    try:
        result = build_live_game_master(store).invoke(start, config, context=context)
    except GraphRecursionError:
        return explorer, game_master.LOST_THREAD

    return result['explorer'], result['messages'][-1].text


def play_turn(state: MemoryState, runtime: Runtime[Context]) -> dict:
    """Done for you. Week 8's play_turn, with the live take_turn."""
    explorer, action = state['explorer'], state['action']
    hero = state.get('hero') or explorer['log'][0].split(' the ')[0]
    model = runtime.context.model
    if model:
        summary, story = state.get('summary', ''), state.get('story', [])
        context = MemoryContext(model=model, hero=hero, story=story_so_far(summary, story))
        explorer, reply = take_turn(explorer, action, context, runtime.store)
        story = story + [f'The player: {action}\nThe game master: {reply}']
        summary, story = update_story(summary, story, model)
        update = {'explorer': explorer, 'reply': reply, 'summary': summary, 'story': story}
    else:
        lines_before = len(explorer['log'])
        explorer = explore_turn(explorer, action)
        reply = '\n'.join(explorer['log'][lines_before:])
        update = {'explorer': explorer, 'reply': reply}

    if state['explorer']['status'] == 'exploring':
        remember_ending(runtime.store, hero, explorer)

    return update


def build_graph(checkpointer: BaseCheckpointSaver, store: BaseStore) -> CompiledStateGraph:
    """Done for you. Week 8's turn graph, with the live play_turn."""
    builder = StateGraph(MemoryState, context_schema=Context)
    builder.add_node(play_turn)
    builder.add_edge(START, 'play_turn')
    builder.add_edge('play_turn', END)
    return builder.compile(checkpointer=checkpointer, store=store)


# ---------- Step 2: the turn, as it happens ----------


def turn_events(
    graph: CompiledStateGraph, slot: str, start: dict | Command, model: BaseChatModel | None
) -> Iterator[dict]:
    """Step 2. Play one turn, from start, and yield what the player should
    see, as dicts, the moment it happens.

    Stream the turn graph with slot_config(slot) as the config,
    context=Context(model=model), stream_mode=['messages', 'custom', 'updates'],
    subgraphs=True and version='v2'. subgraphs=True passes on the parts
    from the game master, a graph that runs inside play_turn.

    - A 'custom' part is the news from announce:
        yield {'kind': 'progress', 'text': part['data']}
    - A 'messages' part's data is (chunk, metadata). If the piece came
      from the 'game_master' node, and its text isn't empty:
        yield {'kind': 'words', 'text': chunk.text}
      Other pieces, like the story's summary, are for the game, not the player.
    - An 'updates' part with part['ns'] empty comes from the turn graph
      itself. (One whose ns isn't empty came from inside the game master:
      skip it, or every question would arrive twice.) If its data has the
      key '__interrupt__', it's a question. The value is the dict from
      week 7's ask(), with 'question' and 'choices'. Yield it with a kind:
        yield {'kind': 'question', **value}
      where value is part['data']['__interrupt__'][0].value.
    - If its data has the key 'play_turn' instead, the turn is over:
        yield {'kind': 'reply', 'text': part['data']['play_turn']['reply']}
      The page shows the reply only when no words were typed out, as when
      there's no model."""
    config = slot_config(slot)
    context = Context(model=model)
    modes = ['messages', 'custom', 'updates']
    for part in graph.stream(
        start, config, context=context, stream_mode=modes, subgraphs=True, version='v2'
    ):
        if part['type'] == 'custom':
            yield {'kind': 'progress', 'text': part['data']}

        elif part['type'] == 'messages':
            chunk, metadata = part['data']
            if metadata['langgraph_node'] == 'game_master' and chunk.text:
                yield {'kind': 'words', 'text': chunk.text}

        # The turn graph's own updates have an empty ns.
        elif not part['ns'] and '__interrupt__' in part['data']:
            value = part['data']['__interrupt__'][0].value
            yield {'kind': 'question', **value}

        elif not part['ns'] and 'play_turn' in part['data']:
            yield {'kind': 'reply', 'text': part['data']['play_turn']['reply']}


# ---------- Done for you: what the page shows after every turn ----------


def describe(explorer: Explorer) -> str:
    """Done for you. Where you are and the ways out, then HP, gold and the bag."""
    room = MAP[explorer['room']]
    ways = ', '.join(room['exits']) or 'none'
    items = ', '.join(f'{item} x{count}' for item, count in explorer['inventory'].items())
    return (
        f'You are at {room["name"]}. Ways out: {ways}.\n'
        f'HP {explorer["hp"]} | Gold {explorer["gold"]} | {items or "an empty bag"}'
    )


def finished(graph: CompiledStateGraph, slot: str) -> ServerSentEvent:
    """Done for you. The last event of every stream: the hero's status,
    and whether the adventure is over."""
    explorer = load_game(graph, slot)
    status = {'status': describe(explorer), 'over': explorer['status'] != 'exploring'}
    return ServerSentEvent(event='done', data=status)


def join_events(
    graph: CompiledStateGraph, store: BaseStore, slot: str, name: str, path: str, model
) -> Iterator[ServerSentEvent]:
    """Done for you. Carry on in a save slot, or start a new game in it."""
    explorer = load_game(graph, slot)
    if explorer:
        yield ServerSentEvent(event='reply', data={'text': f'Welcome back. {explorer["log"][0]}'})
    else:
        hero = create_hero(name.strip() or 'Nobody', path if path in CLASSES else 'warrior')
        explorer = start_exploring(start_adventure(hero))
        new_game(graph, slot, explorer, hero['name'])
        greeting = greet(store, hero['name'], model)
        story = f'{hero["sheet"]}\n\nAt the Lantern Inn, by the North Gate:\n{greeting}'
        yield ServerSentEvent(event='reply', data={'text': f'{story}\n\n{explorer["log"][0]}'})

    # A question can still be waiting from last time.
    question = waiting_question(graph, slot)
    if question:
        yield ServerSentEvent(event='question', data={'kind': 'question', **question})

    yield finished(graph, slot)


# ---------- Step 3: the web game ----------


def send_turn(
    graph: CompiledStateGraph, slot: str, start: dict | Command, model: BaseChatModel | None
) -> Iterator[ServerSentEvent]:
    """Step 3a. The turn as server-sent events, for the page.

    For each item from turn_events(graph, slot, start, model), yield
    ServerSentEvent(event=item['kind'], data=item). When the turn is
    over, yield finished(graph, slot): the page's 'done' event."""
    for item in turn_events(graph, slot, start, model):
        yield ServerSentEvent(event=item['kind'], data=item)

    yield finished(graph, slot)


def create_app(graph: CompiledStateGraph, store: BaseStore, model: BaseChatModel | None) -> FastAPI:
    """The page, /join and /undo are done for you. Step 3b: add two routes
    under them, each with response_class=EventSourceResponse.

    - '/play', on a plain def that takes slot: str and action: str. It
      plays the action: yield from send_turn(graph, slot, {'action': action}, model)
    - '/answer', on a plain def that takes slot: str and reply: str. It
      answers the question: yield from send_turn() with Command(resume=reply).

    They're plain def, not async def: the saves file's checkpointer only
    works the ordinary way, so the routes use stream(), not astream().
    FastAPI runs a plain def route in a separate thread, so players still
    don't wait in line for each other."""
    app = FastAPI()

    @app.get('/', response_class=HTMLResponse)
    def page() -> str:
        return PAGE_FILE.read_text()

    @app.get('/join', response_class=EventSourceResponse)
    def join(slot: str, name: str = '', path: str = '') -> Iterator[ServerSentEvent]:
        yield from join_events(graph, store, slot, name, path, model)

    @app.get('/undo', response_class=EventSourceResponse)
    def take_back(slot: str) -> Iterator[ServerSentEvent]:
        yield ServerSentEvent(event='reply', data={'text': undo(graph, slot)})
        yield finished(graph, slot)

    @app.get('/play', response_class=EventSourceResponse)
    def play(slot: str, action: str) -> Iterator[ServerSentEvent]:
        yield from send_turn(graph, slot, {'action': action}, model)

    @app.get('/answer', response_class=EventSourceResponse)
    def answer(slot: str, reply: str) -> Iterator[ServerSentEvent]:
        yield from send_turn(graph, slot, Command(resume=reply), model)

    return app


def main() -> None:
    """Done for you. Open the saves and memories, and start the server."""
    try:
        model = get_model()

        # The page shows what's happening, so the server's terminal doesn't
        # need the waiting timer.
        model.callbacks = []
    except ValueError as error:
        model = None
        print(f'{error}\nPlaying without the game master, using plain commands.\n')

    graph = build_graph(open_saves(), open_memories())
    app = create_app(graph, graph.store, model)
    print('Lanternfell is ready. Open http://127.0.0.1:8000 in your web browser.')
    print('Press Ctrl+C to stop the server.\n')
    uvicorn.run(app, host='127.0.0.1', port=8000)


if __name__ == '__main__':
    main()
