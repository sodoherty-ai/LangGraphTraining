"""Day 2 demo: the slow oracle.

Run it from this day's folder:
    uv run demos/the_slow_oracle.py

The oracle of Grafholt answers questions, when she feels like it.
Sometimes she ponders for far too long. The node gives her one second
before it gives up and tries again, then a polite answer from code. No
model is needed: she just waits. The numbered comments match the lesson.
"""

import asyncio
import time
from dataclasses import dataclass
from typing import TypedDict

from langgraph.errors import NodeError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy

TIMEOUT = 1.0


@dataclass
class Context:
    ponder: list[float]  # how long she ponders on each attempt, in seconds


class OracleState(TypedDict, total=False):
    question: str
    answer: str


# 1. An async node: only these can be stopped part way through.
async def consult(state: OracleState, runtime: Runtime[Context]) -> dict:
    attempt = runtime.execution_info.node_attempt
    seconds = runtime.context.ponder[attempt - 1]
    print(f'  Attempt {attempt}: the oracle ponders for {seconds} seconds...')
    await asyncio.sleep(seconds)
    return {'answer': 'Yes, but not today.'}


def oracle_silent(state: OracleState, error: NodeError) -> dict:
    print(f'  Gave up: {type(error.error).__name__}')
    return {'answer': 'The oracle is silent. Ask again tomorrow.'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(OracleState, context_schema=Context)

    # 2. A timeout, a retry policy and an error handler, together.
    builder.add_node(
        'consult',
        consult,
        timeout=TIMEOUT,
        retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.1, jitter=False),
        error_handler=oracle_silent,
    )
    builder.add_edge(START, 'consult')
    builder.add_edge('consult', END)
    return builder.compile()


async def ask(graph: CompiledStateGraph, ponder: list[float]) -> None:
    started = time.monotonic()

    # 3. An async node needs ainvoke(), as in week 9.
    result = await graph.ainvoke({'question': 'Will it rain?'}, context=Context(ponder))
    print(f'  "{result["answer"]}" ({time.monotonic() - started:.1f}s)\n')


async def main() -> None:
    graph = build_graph()
    print('1. A quick answer:')
    await ask(graph, [0.2])

    print('2. Too slow, then quick:')
    await ask(graph, [3, 0.2])

    print('3. Too slow, twice:')
    await ask(graph, [3, 3])


if __name__ == '__main__':
    asyncio.run(main())
