"""Day 4, exercise 1: the smithy.

The smith of Grafholt takes orders for blades. Each one is forged in a
fire of its own, so they can all be forged at once. When every blade is
ready, the order is wrapped and sent, in one go. Write it with the
Functional API: make forge() a task, then write the entrypoint.

    smithy(order): forge each item, all at once -> wrap_order -> the delivery note

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_smithy.py
"""

import time

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task

FORGING_SECONDS = 1.0
ORDER = ['sword', 'dagger', 'axe head']


# Make forge() a task, with the @task decorator.
@task
def forge(item: str) -> str:
    """Done for you, apart from the decorator. Forge one item."""
    time.sleep(FORGING_SECONDS)
    return f'a fine {item}'


@task
def wrap_order(blades: list[str]) -> str:
    """Done for you. Wrap the whole order, and write the delivery note."""
    return f'Delivered: {", ".join(blades)}.'


@entrypoint(checkpointer=InMemorySaver())
def smithy(order: list[str]) -> str:
    """Forge every item in the order at once, then wrap them together.

    1. Start a forge() task for each item in order, and keep the futures
       in a list. Don't call .result() yet, or they'd run one at a time.
    2. Wait for them: a list of future.result(), in the same order.
    3. Return wrap_order(that list).result()."""
    futures = [forge(item) for item in order]
    blades = [future.result() for future in futures]
    return wrap_order(blades).result()


def main() -> None:
    config = {'configurable': {'thread_id': 'order-1'}}
    started = time.monotonic()
    note = smithy.invoke(ORDER, config)
    print(note)
    print(f'{len(ORDER)} items in {time.monotonic() - started:.1f} seconds.')


if __name__ == '__main__':
    main()
