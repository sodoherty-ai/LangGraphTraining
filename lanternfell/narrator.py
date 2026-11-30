"""Week 4 capstone: the narrator.

The player types anything. A model works out what they mean, last week's
explore graph plays the turn, and a model tells the player what happened.

    START -> understand -> play -> narrate -> END

The model never decides what happens. It only understands and describes.
The map, the locked doors and the dice stay in explore.py.

Check your work, from week04_adding_an_llm/day5_capstone:
    uv run pytest
"""

from dataclasses import dataclass
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy
from pydantic import BaseModel, Field

from lanternfell.explore import MAP, Explorer
from lanternfell.explore import take_turn as explore_turn

UNDERSTAND_PROMPT = (
    'You turn what a player types in a text adventure into a game action. '
    'The actions are: go (in one or more directions), buy (an item), search, '
    'use (an item) and rest. '
    'The player is at {room}. The ways out are: {exits}. '
    "If the player's words don't match any action, use the verb 'unknown'."
)

NARRATOR_STYLE = (
    'You are the narrator of Lanternfell, a misty fantasy text adventure. '
    'Retell what just happened in two or three vivid sentences, in the second person. '
    'Use only the events you are given. Never invent exits, items, people or results.'
)

NARRATE_PROMPT = 'The player is now at {room}. This is what just happened:\n{events}'


class Action(BaseModel):
    """Step 1. What the player wants to do this turn.

    Two fields, each with a Field(description=...) written for the model:

        verb    one of 'go', 'buy', 'search', 'use', 'rest' or 'unknown'
        target  a str, with default='' (directions for go, an item for
                buy and use, otherwise empty)
    """

    # TODO: the two fields
    verb: str = 'unknown'  # TODO: replace this placeholder


class NarratorState(TypedDict, total=False):
    explorer: Explorer  # the game so far, from week 3
    text: str  # what the player typed
    command: str  # the command for explore.py, like 'go north'
    events: list[str]  # the log lines this turn added
    narration: str  # what the player is shown


@dataclass
class Context:
    model: BaseChatModel


def understand(state: NarratorState, runtime: Runtime[Context]) -> dict:
    """Step 2. Turn what the player typed into a command for explore.py.

    1. Fill in UNDERSTAND_PROMPT with the room's name, and its exits joined
       by ', ' (both from MAP). Send it as a SystemMessage, followed by the
       player's text as a HumanMessage.
    2. Use with_structured_output(Action, include_raw=True).
    3. If 'parsed' is None, the command is 'unknown'. Otherwise it's the
       verb and target joined by a space, with any spare space stripped.
    """

    # TODO
    return {}


def play(state: NarratorState) -> dict:
    """Done for you. Play the turn with last week's game, and keep the log
    lines it added."""
    before = state['explorer']
    after = explore_turn(before, state['command'])
    return {'explorer': after, 'events': after['log'][len(before['log']) :]}


def narrate(state: NarratorState, runtime: Runtime[Context]) -> dict:
    """Step 3. Ask the model to retell this turn's events.

    Send a SystemMessage(NARRATOR_STYLE), then a HumanMessage of
    NARRATE_PROMPT filled in with the room's name (where the player is
    now) and the events, one per line. Return the reply's text, stripped,
    as {'narration': ...}.
    """

    # TODO
    return {}


def build_graph() -> CompiledStateGraph:
    """Step 4. START -> understand -> play -> narrate -> END, with
    context_schema=Context. Give the two nodes that call the model a
    RetryPolicy(max_attempts=3, initial_interval=0.1)."""

    # TODO
    builder = StateGraph(NarratorState)
    return builder.compile()


def take_turn(explorer: Explorer, text: str, model: BaseChatModel) -> tuple[Explorer, str]:
    """Done for you. Play one turn. Returns the explorer after the turn,
    and the narration to show the player."""
    result = build_graph().invoke(
        {'explorer': explorer, 'text': text}, context=Context(model=model)
    )
    return result['explorer'], result['narration']
