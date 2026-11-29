"""Day 4, exercise 2: the riddle door.

Less help this time: you write every function, from its docstring.
A stone door asks a riddle. The player's guesses are passed in up front, as a list, and
the graph tries them one at a time until the door opens, or the player
runs out of tries.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

ANSWER = 'echo'
MAX_TRIES = 3


class RiddleState(TypedDict, total=False):
    guesses: list[str]  # every guess the player will make, in order
    tries: int  # how many guesses have been checked so far
    log: Annotated[list[str], operator.add]
    door: str  # 'open' or 'sealed' at the end


def check_guess(state: RiddleState) -> Command[Literal['check_guess', 'open_door', 'seal_door']]:
    """Check the next guess: state['guesses'][state['tries']].

    Compare it with ANSWER, ignoring case and spaces at the ends.
    Always add 1 to tries.
    Right:                    log 'You say "<guess>". The door rumbles.', go to 'open_door'
    Wrong, with tries left:   log 'You say "<guess>". Nothing happens.', go round again
    Wrong, and that was the MAX_TRIES-th guess, or there are no more
    guesses in the list:      log 'You say "<guess>". Nothing happens.', go to 'seal_door'

    (Use 'Nothing happens.' for every wrong guess. The <guess> in the log
    is the guess exactly as it was in the list.)
    """

    # TODO
    raise NotImplementedError


def open_door(state: RiddleState) -> dict:
    """Set door to 'open', and log 'The door swings open.'"""

    # TODO
    raise NotImplementedError


def seal_door(state: RiddleState) -> dict:
    """Set door to 'sealed', and log 'The door seals itself shut.'"""

    # TODO
    raise NotImplementedError


def build_graph() -> CompiledStateGraph:
    """Wire it up: START -> check_guess, which loops or moves on by itself,
    then open_door and seal_door both go to END."""

    # TODO
    raise NotImplementedError


def solve(guesses: list[str]) -> RiddleState:
    """Run the graph for these guesses, starting with tries at 0, using a
    recursion limit of 10. Return the final state."""

    # TODO
    raise NotImplementedError


if __name__ == '__main__':
    for line in solve(['a shadow', 'Echo'])['log']:
        print(line)
