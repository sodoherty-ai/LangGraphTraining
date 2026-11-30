"""Day 3, exercise 2: the wishing well.

Drop a coin in the old well on the green, make a wish, and the well
whispers back. This time the whole thing is async: the node, and the
loop that passes on the well's words.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

MAX_WISHES = 3
WELL_PROMPT = (
    'You are the wishing well on the village green of Lanternfell. Answer the wish in '
    'one or two whispered, riddling sentences.'
)


@dataclass
class Context:
    model: BaseChatModel


async def whisper(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """An async node. Await runtime.context.model.ainvoke() with
    SystemMessage(WELL_PROMPT) in front of state['messages'], and return
    the reply in the messages key."""
    messages = [SystemMessage(WELL_PROMPT)] + state['messages']
    reply = await runtime.context.model.ainvoke(messages)
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> whisper -> END."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(whisper)
    builder.add_edge(START, 'whisper')
    builder.add_edge('whisper', END)
    return builder.compile()


async def listen(graph: CompiledStateGraph, wish: str, context: Context) -> AsyncIterator[str]:
    """An async generator. Yield the well's words as they're written.

    Loop with async for over graph.astream(), from
    {'messages': [HumanMessage(wish)]}, with context=context and
    stream_mode='messages'. Each part is (chunk, metadata). Yield
    chunk.text for each one whose text isn't empty."""
    start = {'messages': [HumanMessage(wish)]}
    async for chunk, metadata in graph.astream(start, context=context, stream_mode='messages'):
        if chunk.text:
            yield chunk.text


async def make_a_wish(graph: CompiledStateGraph, wish: str, context: Context) -> None:
    """Done for you. Print the well's words as they come."""
    print('The well: ', end='', flush=True)
    async for words in listen(graph, wish, context):
        print(words, end='', flush=True)

    print('\n')


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    print('Drop a coin and make a wish, like: I wish to find the hidden gold.')
    print('Press Enter on an empty line to leave.\n')
    for coin in range(MAX_WISHES):
        wish = input('You wish: ').strip()
        if not wish:
            break

        asyncio.run(make_a_wish(graph, wish, context))


if __name__ == '__main__':
    main()
