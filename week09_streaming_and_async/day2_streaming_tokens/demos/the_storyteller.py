"""Day 2 demo: the storyteller.

Run it from this day's folder, after setting up .env:
    uv run demos/the_storyteller.py

Ask the storyteller by the fire for a tale, and watch it come out word by
word as the model writes it, instead of all at once at the end. The
numbered comments match the lesson.
"""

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


def tell(state: MessagesState, runtime: Runtime[Context]) -> dict:
    # 1. An ordinary invoke(). Nothing here knows about streaming.
    tale = runtime.context.model.invoke([SystemMessage(STORYTELLER_PROMPT)] + state['messages'])
    return {'messages': [tale]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(tell)
    builder.add_edge(START, 'tell')
    builder.add_edge('tell', END)
    return builder.compile()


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
        start = {'messages': [HumanMessage(asked)]}

        # 2. stream_mode='messages' hands over each piece of the reply as the
        #    model writes it: a chunk of the message, and some metadata.
        for chunk, metadata in graph.stream(start, context=context, stream_mode='messages'):
            # 3. end='' keeps the pieces on one line, and flush=True shows
            #    each one at once, instead of waiting for the line to end.
            print(chunk.text, end='', flush=True)

        print('\n')


if __name__ == '__main__':
    main()
