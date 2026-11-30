"""Week 6 capstone: save, load and undo.

One small graph plays one turn, and a checkpointer saves the game after
every turn. Each save slot is a thread, so every player can keep their own
adventures, and they're still there after you quit:

    START -> play_turn -> END

Check your work, from week06_persistence/day5_capstone:
    uv run pytest
"""

import sqlite3
from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell import game_master
from lanternfell.explore import Explorer
from lanternfell.explore import take_turn as explore_turn

SAVE_FILE = 'lanternfell_saves.sqlite'
BACK_IN_TIME = 'Time folds back on itself. You are where you were a turn ago.'
NOTHING_TO_UNDO = 'There is nothing to undo yet.'


class SaveState(TypedDict):
    explorer: Explorer  # the whole game, from week 3
    action: str  # what the player typed this turn
    reply: str  # what the game said back


@dataclass
class Context:
    model: BaseChatModel | None = None  # None plays week 3's plain commands


def slot_config(slot: str) -> dict:
    """Done for you. The config for a save slot. Each slot is a thread."""
    return {'configurable': {'thread_id': slot}}


# ---------- Step 1: the turn graph ----------


def play_turn(state: SaveState, runtime: Runtime[Context]) -> dict:
    """Step 1a. Play one turn.

    If runtime.context.model is set, use the game master from week 5:
        game_master.take_turn(explorer, action, model, show_steps=True)
    It returns (explorer, reply).

    If it's None, use week 3's explore_turn(explorer, action), which returns
    the new explorer. The reply is the new log lines, joined with '\\n'.

    Return the new explorer and the reply."""

    # TODO
    return {}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Step 1b. START -> play_turn -> END, with context_schema=Context,
    compiled with the checkpointer."""

    # TODO
    builder = StateGraph(SaveState, context_schema=Context)
    return builder.compile()


# ---------- Step 2: new game, load and play ----------


def new_game(graph: CompiledStateGraph, slot: str, explorer: Explorer) -> None:
    """Step 2a. Save a brand new game in the slot, without playing a turn.

    Use graph.update_state() with the slot's config, setting explorer to
    the new explorer, action to '' and reply to the explorer's first log
    line. Pass as_node='play_turn', so the save looks like a finished turn."""

    # TODO


def load_game(graph: CompiledStateGraph, slot: str) -> Explorer | None:
    """Step 2b. Return the explorer saved in the slot, or None if the slot
    is empty. A slot is empty when its state has no values."""

    # TODO
    return None


def play(graph: CompiledStateGraph, slot: str, action: str, model: BaseChatModel | None) -> str:
    """Step 2c. Play one turn in the slot, and return the reply.

    The input is just {'action': action}: the checkpointer brings back the
    rest. Pass the slot's config, and context=Context(model=model)."""

    # TODO
    return ''


# ---------- Step 3: undo ----------


def undo(graph: CompiledStateGraph, slot: str) -> str:
    """Step 3. Go back to before the last turn, and return a message.

    Get the turn number now: the 'turn' in the current state's explorer.
    Then go through graph.get_state_history() for the slot, newest first,
    and find the first snapshot that:
        - has finished (snapshot.next is empty), and
        - has an explorer whose turn is less than now.

    Fork from it: graph.update_state(snapshot.config, {'reply': BACK_IN_TIME}).
    The fork becomes the newest save, so the game carries on from there.
    Return BACK_IN_TIME.

    If no snapshot fits, change nothing and return NOTHING_TO_UNDO."""

    # TODO
    return NOTHING_TO_UNDO


# ---------- Step 4: save slots on disk ----------


def open_saves(path: str = SAVE_FILE) -> SqliteSaver:
    """Step 4a. Return a SqliteSaver that keeps its saves in the file at path.

    Connect with sqlite3.connect(path, check_same_thread=False), and pass
    the connection to SqliteSaver."""

    # TODO
    return None


def save_slots(checkpointer: BaseCheckpointSaver) -> list[str]:
    """Step 4b. Return the names of every save slot, sorted.

    checkpointer.list(None) gives every checkpoint of every thread. Each
    one's .config['configurable']['thread_id'] is its slot."""

    # TODO
    return []
