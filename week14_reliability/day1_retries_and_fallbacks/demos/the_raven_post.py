"""Day 1 demo: the raven post.

Run it from this day's folder:
    uv run demos/the_raven_post.py

A raven carries a letter from Grafholt to the mill on the Hollow river.
Storms turn it back, but storms pass, so the post office tries again,
waiting a little longer each time. If the storm never ends, a rider
takes the letter instead. No model is needed. The numbered comments
match the lesson.
"""

import time
from dataclasses import dataclass
from typing import TypedDict

from langgraph.errors import NodeError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy


class StormError(Exception):
    """The weather turned the raven back. Storms pass, so try again."""


class NoAddressError(Exception):
    """The letter has no address. Trying again won't help."""


@dataclass
class Context:
    storms: int  # how many times a storm turns the raven back


class PostState(TypedDict, total=False):
    letter: str
    address: str
    delivered_by: str


# 1. retry_on chooses which errors are worth another try.
def worth_retrying(error: Exception) -> bool:
    return isinstance(error, StormError)


def send_raven(state: PostState, runtime: Runtime[Context]) -> dict:
    # 3. runtime.execution_info says which attempt this is, and when the first began.
    info = runtime.execution_info
    waited = time.time() - info.node_first_attempt_time
    print(f'  Attempt {info.node_attempt}, {waited:.1f}s after the first: ', end='')

    if not state['address']:
        print('the letter has no address.')
        raise NoAddressError('no address on the letter')

    if info.node_attempt <= runtime.context.storms:
        print('a storm turns the raven back.')
        raise StormError('a storm')

    print('the raven sets off, and the letter arrives.')
    return {'delivered_by': 'raven'}


# 4. The error handler runs when every attempt has failed.
def send_rider(state: PostState, error: NodeError) -> dict:
    if isinstance(error.error, StormError):
        print('  The ravens stay home. A rider takes the letter instead.')
        return {'delivered_by': 'rider'}

    print(f'  Not sent: {error.error}. The letter goes back to the sender.')
    return {'delivered_by': 'nobody'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(PostState, context_schema=Context)

    # 2. Wait 0.5s before the second attempt, then twice as long each time.
    policy = RetryPolicy(
        max_attempts=3,
        initial_interval=0.5,
        backoff_factor=2.0,
        jitter=False,
        retry_on=worth_retrying,
    )
    builder.add_node('send_raven', send_raven, retry_policy=policy, error_handler=send_rider)
    builder.add_edge(START, 'send_raven')
    builder.add_edge('send_raven', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()
    letter = {'letter': 'Ten sacks of flour, please.', 'address': 'The mill, Hollow river'}

    print('1. Two storms, then fair weather:')
    result = graph.invoke(letter, context=Context(storms=2))
    print(f'  Delivered by: {result["delivered_by"]}\n')

    print('2. A storm that never ends:')
    result = graph.invoke(letter, context=Context(storms=99))
    print(f'  Delivered by: {result["delivered_by"]}\n')

    print('3. A letter with no address:')
    result = graph.invoke({**letter, 'address': ''}, context=Context(storms=0))
    print(f'  Delivered by: {result["delivered_by"]}')


if __name__ == '__main__':
    main()
