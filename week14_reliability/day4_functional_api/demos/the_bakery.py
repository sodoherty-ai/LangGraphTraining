"""Day 4 demo: the bakery.

Run it from this day's folder:
    uv run demos/the_bakery.py

The baker of Grafholt bakes a list of loaves, all in the oven at once,
written with the Functional API: plain Python functions, with
@entrypoint and @task. On Tuesday the oven breaks part way through, and
the day carries on from where it stopped. No model is needed. The
numbered comments match the lesson.
"""

import time
from dataclasses import dataclass

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task

BAKING_SECONDS = 1


@dataclass
class Oven:
    """The oven, outside the workflow. It can break once, on one loaf."""

    breaks_on: str = ''


class OvenBroke(Exception):
    """The oven broke, and the run stopped."""


oven = Oven()
oven_log: list[str] = []  # every loaf that went into the oven


# 1. A task: one unit of work. Its result is saved when it finishes.
@task
def bake_loaf(loaf: str) -> str:
    oven_log.append(loaf)
    time.sleep(BAKING_SECONDS)
    if loaf == oven.breaks_on:
        oven.breaks_on = ''
        print(f'  The oven breaks while baking the {loaf} loaf!')
        raise OvenBroke(f'the oven broke on the {loaf} loaf')

    return f'{loaf} loaf'


# 2. The entrypoint: the workflow, as one plain function.
@entrypoint(checkpointer=InMemorySaver())
def bake_day(order: list[str], previous: int | None) -> entrypoint.final[list[str], int]:
    print(f"  The baker reads the day's list: {', '.join(order)}.")

    # 3. Calling a task starts it, and returns a future. Start them all, then wait.
    futures = [bake_loaf(loaf) for loaf in order]
    loaves = [future.result() for future in futures]

    # 4. previous is what the last finished run on this thread saved.
    baked_before = previous or 0
    print(f'  {len(loaves)} loaves today, and {baked_before} before on this thread.')
    return entrypoint.final(value=loaves, save=baked_before + len(loaves))


def main() -> None:
    config = {'configurable': {'thread_id': 'grafholt-bakery'}}
    order = ['rye', 'oat', 'wheat']

    print('Monday:')
    started = time.monotonic()
    loaves = bake_day.invoke(order, config)
    print(f'  Out of the oven: {", ".join(loaves)} ({time.monotonic() - started:.1f}s)')

    # 5. A run that stops part way carries on from its last save, as with a graph.
    print('Tuesday:')
    oven.breaks_on = 'wheat'
    oven_log.clear()
    try:
        bake_day.invoke(order, config)
    except OvenBroke:
        print('  The oven is mended. Carrying on...')
        loaves = bake_day.invoke(None, config)

    print(f'  Out of the oven: {", ".join(loaves)}')
    print(f'  Into the oven today: {", ".join(sorted(oven_log))}')


if __name__ == '__main__':
    main()
