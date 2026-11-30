"""Day 3 demo: the storyteller, async.

Run it from this day's folder, after setting up .env:
    uv run demos/the_async_storyteller.py

Day 2's storyteller, written the async way: an async node that awaits
the model, and an async loop over the stream. It tells its tales exactly
as before. The numbered comments match the lesson.
"""

import asyncio
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

MAX_TALES = 3
STORYTELLER_PROMPT = (
    'You are the old storyteller by the fire at the Lantern Inn in Lanternfell. '
    'Tell a short tale about what the listener asks for, in four or five sentences.'
)


@dataclass
class Context:
    model: BaseChatModel


# 4. The node is async def, and awaits ainvoke(), the model's async invoke().
async def tell(state: MessagesState, runtime: Runtime[Context]) -> dict:
    messages = [SystemMessage(STORYTELLER_PROMPT)] + state['messages']
    tale = await runtime.context.model.ainvoke(messages)
    return {'messages': [tale]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(tell)
    builder.add_edge(START, 'tell')
    builder.add_edge('tell', END)
    return builder.compile()


async def tell_tale(graph: CompiledStateGraph, asked: str, context: Context) -> None:
    start = {'messages': [HumanMessage(asked)]}

    # 5. astream() is the async stream(). Loop over it with async for.
    async for chunk, metadata in graph.astream(start, context=context, stream_mode='messages'):
        print(chunk.text, end='', flush=True)


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    print('Ask the storyteller for a tale, like: a tale about the wolf in the woods.')
    print('Press Enter on an empty line to leave.\n')
    for tale in range(MAX_TALES):
        asked = input('You ask: ').strip()
        if not asked:
            break

        print('Storyteller: ', end='', flush=True)

        # 6. asyncio.run() runs the async part, and waits until it's done.
        asyncio.run(tell_tale(graph, asked, context))
        print('\n')


if __name__ == '__main__':
    main()
