"""Day 1, exercise 1: the ferry.

The ferry takes travellers across the Hollow river. Fog and high water
stop it for a while, but they pass, so it's worth trying again. A hole
in the hull doesn't mend itself, so trying again is a waste of time.
Write should_retry(), then build_graph() with a retry policy that uses it.

    START -> cross (tried up to 4 times) -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_ferry.py
"""

from dataclasses import dataclass, field
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy

MAX_ATTEMPTS = 4
FIRST_WAIT = 0.2  # seconds before the second attempt


class FogError(Exception):
    """Fog on the river. It lifts in time."""


class HighWaterError(Exception):
    """The river is running high. It goes down in time."""


class HoleInHullError(Exception):
    """The ferry has a hole in it. Waiting won't mend it."""


@dataclass
class River:
    """Done for you. What the river does on each try, in order: an error
    to raise, or None for a calm crossing. After the list runs out, every
    crossing is calm."""

    weather: list[Exception | None]
    tries: int = 0
    log: list[str] = field(default_factory=list)

    def cross(self) -> None:
        self.tries += 1
        trouble = self.weather.pop(0) if self.weather else None
        if trouble is None:
            print(f'  Try {self.tries}: the ferry crosses.')
            return

        print(f'  Try {self.tries}: {trouble}.')
        raise trouble


@dataclass
class Context:
    river: River


class FerryState(TypedDict, total=False):
    travellers: list[str]
    crossed: bool


def should_retry(error: Exception) -> bool:
    """Return True if the error is worth another try: a FogError or a
    HighWaterError. Return False for anything else, like a HoleInHullError."""
    return isinstance(error, (FogError, HighWaterError))


def cross(state: FerryState, runtime: Runtime[Context]) -> dict:
    """Done for you. One try at crossing the river."""
    runtime.context.river.cross()
    return {'crossed': True}


def build_graph() -> CompiledStateGraph:
    """Add the node cross, with
        RetryPolicy(max_attempts=MAX_ATTEMPTS, initial_interval=FIRST_WAIT, retry_on=should_retry)
    as its retry_policy. Use the names MAX_ATTEMPTS and FIRST_WAIT, not
    their numbers, so the tests can make the waits shorter.

    Then the edges: START to cross, and cross to END. Remember
    context_schema=Context."""
    policy = RetryPolicy(
        max_attempts=MAX_ATTEMPTS, initial_interval=FIRST_WAIT, retry_on=should_retry
    )

    builder = StateGraph(FerryState, context_schema=Context)
    builder.add_node('cross', cross, retry_policy=policy)
    builder.add_edge(START, 'cross')
    builder.add_edge('cross', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()
    days = {
        'Monday': [FogError('fog on the river'), HighWaterError('the river is too high')],
        'Tuesday': [HoleInHullError('a hole in the hull')],
        'Wednesday': [FogError('thick fog')] * 5,
    }
    for day, weather in days.items():
        print(f'{day}:')
        try:
            graph.invoke({'travellers': ['Brin', 'Wren']}, context=Context(River(weather)))
            print('  Everyone is across.')
        except Exception as error:
            print(f'  The ferry stays in port today ({type(error).__name__}).')


if __name__ == '__main__':
    main()
