"""Week 16 capstone: Grafholt goes live, on the LangGraph server. (Reference solution)

langgraph.json, at the top of the repo, serves three graphs from here:

    game            one turn, on the player's save thread:
                    START -> play_turn -> check_quest -> record_session -> END
    daily_quest     a cron runs it each morning, and posts the day's quest
    nightly_report  a background run, that reviews every session

The graphs share what they know through the server's store:

    ('quests',)     the day's quest, posted by daily_quest, read by the game
    ('sessions',)   each save's turns, written by the game, read by the report

Check your work, from week16_deployment/day5_capstone:
    uv run pytest

Then start the server, from the top of the repo:
    uv run langgraph dev --no-browser
"""

import operator
import random
from datetime import UTC, datetime
from typing import Annotated, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore

from grafholt import game_master, report
from grafholt.explore import MAP, START_ROOM, Explorer
from grafholt.llm import get_model

START_HP = 20
START_GOLD = 15
START_KIT = {'potion': 1}
QUEST_ROOMS = ['wood', 'ruins', 'crypt', 'maze']
QUEST_REWARD = 10
QUESTS = ('quests',)
SESSIONS = ('sessions',)
ENDINGS = {'escaped': 'escaped', 'dead': 'dead'}  # anything else is 'quit', for now


class LiveState(TypedDict, total=False):
    action: str  # what the player typed this turn
    reply: str  # what the game said back
    explorer: Explorer  # the whole game, from week 3
    turns: Annotated[list[dict], operator.add]  # every turn on this save
    quests_done: Annotated[list[str], operator.add]  # the date of each quest done


def new_explorer() -> Explorer:
    """Done for you. A hero at the start of a new game."""
    return {
        'hp': START_HP,
        'gold': START_GOLD,
        'inventory': dict(START_KIT),
        'log': [],
        'turn': 0,
        'room': START_ROOM,
        'status': 'exploring',
        'found': [],
    }


def today() -> str:
    """Done for you. Today's date in UTC, like '2026-12-01'."""
    return datetime.now(UTC).date().isoformat()


def todays_quest(store: BaseStore) -> dict | None:
    """Done for you. Today's quest from the store, or None if there isn't one."""
    item = store.get(QUESTS, 'today')
    if item is None or item.value['date'] != today():
        return None

    return item.value


# ---------- Step 1: play a turn ----------


def play_turn(state: LiveState) -> dict:
    """Step 1. Play one turn with the game master from week 5.

    1. The explorer is state's 'explorer'. The first turn of a new save
       has none, so use new_explorer() then.
    2. Play the turn: game_master.take_turn(explorer, state['action'],
       get_model()) returns the explorer after the turn, and the reply.
       The node calls get_model() itself, because a model can't be sent
       to the server.
    3. Return the new explorer and the reply."""

    explorer = state.get('explorer') or new_explorer()
    explorer, reply = game_master.take_turn(explorer, state['action'], get_model())
    return {'explorer': explorer, 'reply': reply}


# ---------- Step 2: the day's quest ----------


def check_quest(state: LiveState, runtime: Runtime) -> dict:
    """Step 2. Pay the hero if this turn finished today's quest.

    1. quest = todays_quest(runtime.store). If it's None, return {}.
    2. The quest is done when the explorer's 'room' is the quest's
       'room', and the quest's 'date' isn't in state's 'quests_done'
       (it may not be there yet: use .get() with []). If not, return {}.
    3. If it's done, return:
       - the explorer, with the quest's 'reward' added to its 'gold'.
         Make a new dict, {**explorer, 'gold': ...}, as the state's old
         explorer must not change.
       - the reply, with this on the end, after a space:
             f'Quest complete! The elder pays you {reward} gold.'
       - quests_done: a list holding the quest's 'date'."""

    quest = todays_quest(runtime.store)
    if quest is None:
        return {}

    explorer = state['explorer']
    if explorer['room'] != quest['room'] or quest['date'] in state.get('quests_done', []):
        return {}

    reward = quest['reward']
    return {
        'explorer': {**explorer, 'gold': explorer['gold'] + reward},
        'reply': f'{state["reply"]} Quest complete! The elder pays you {reward} gold.',
        'quests_done': [quest['date']],
    }


# ---------- Step 3: record the session ----------


def record_session(state: LiveState, config: RunnableConfig, runtime: Runtime) -> dict:
    """Step 3. Add this turn to the save's turns, and keep the whole
    session in the store, for the nightly report.

    1. The turn is a dict, like those in week 13's yesterday.json:
           {'action': state['action'], 'reply': state['reply'],
            'room': the name of the explorer's room, from MAP}
       MAP[room]['name'] is a room's name, like 'the Old Ruins'.
    2. The server tells the graph who's playing, and which thread this
       is, in config['configurable']: 'langgraph_auth_user_id' is the
       player, and 'thread_id' the save. Use .get(), with 'guest' as the
       player when there's no one: a test, or a server without auth.
    3. Put the session in the store, under SESSIONS, with the thread_id
       as its key. A session is a dict, as week 13's report reads it:
           {'player': the player,
            'hero': f'{player.title()} of Grafholt',
            'ending': ENDINGS.get(the explorer's 'status', 'quit'),
            'turns': state's 'turns' (use .get(), with []) + [turn]}
    4. Return {'turns': [turn]}. The reducer adds it to the save's turns."""

    explorer = state['explorer']
    turn = {
        'action': state['action'],
        'reply': state['reply'],
        'room': MAP[explorer['room']]['name'],
    }

    player = config['configurable'].get('langgraph_auth_user_id', 'guest')
    thread_id = config['configurable'].get('thread_id')
    session = {
        'player': player,
        'hero': f'{player.title()} of Grafholt',
        'ending': ENDINGS.get(explorer['status'], 'quit'),
        'turns': state.get('turns', []) + [turn],
    }
    runtime.store.put(SESSIONS, thread_id, session)
    return {'turns': [turn]}


def make_game() -> CompiledStateGraph:
    """Done for you. The game: START -> play_turn -> check_quest -> record_session -> END."""
    builder = StateGraph(LiveState)
    builder.add_node(play_turn)
    builder.add_node(check_quest)
    builder.add_node(record_session)
    builder.add_edge(START, 'play_turn')
    builder.add_edge('play_turn', 'check_quest')
    builder.add_edge('check_quest', 'record_session')
    builder.add_edge('record_session', END)
    return builder.compile()


# ---------- The daily quest. Done for you ----------


class QuestState(TypedDict, total=False):
    quest: dict


def quest_for(day: str) -> dict:
    """The quest for one day. The same day always gets the same quest."""
    room = random.Random(day).choice(QUEST_ROOMS)
    text = f'The elder asks you to bring back word from {MAP[room]["name"]}.'
    return {'date': day, 'room': room, 'reward': QUEST_REWARD, 'text': text}


def post_quest(state: QuestState, runtime: Runtime) -> dict:
    quest = quest_for(today())
    runtime.store.put(QUESTS, 'today', quest)
    return {'quest': quest}


def make_daily_quest() -> CompiledStateGraph:
    builder = StateGraph(QuestState)
    builder.add_node(post_quest)
    builder.add_edge(START, 'post_quest')
    builder.add_edge('post_quest', END)
    return builder.compile()


# ---------- The nightly report. Done for you ----------


class NightlyState(TypedDict, total=False):
    sessions: int  # how many sessions were reviewed
    report: str


def review_sessions(state: NightlyState, runtime: Runtime) -> dict:
    """Week 13's nightly report, on every session the game recorded."""
    items = runtime.store.search(SESSIONS, limit=1000)
    sessions = [item.value for item in items if item.value['turns']]
    if not sessions:
        return {'sessions': 0, 'report': 'No one played today.'}

    return {'sessions': len(sessions), 'report': report.nightly(sessions, get_model())}


def make_nightly_report() -> CompiledStateGraph:
    builder = StateGraph(NightlyState)
    builder.add_node(review_sessions)
    builder.add_edge(START, 'review_sessions')
    builder.add_edge('review_sessions', END)
    return builder.compile()
