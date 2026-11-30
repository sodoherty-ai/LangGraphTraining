"""Day 4, exercise 2: the storyteller. (Reference solution)

By the fire at the Lantern Inn, the storyteller, a subgraph, tells a
short tale. Then the innkeeper's graph asks the model for a title, to
write on the board. Both use the model, so a 'messages' stream has the
words of both. The listeners should only hear the story. Your code
streams the evening, and passes on only the storyteller's words.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_storyteller.py
"""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

TELL_PROMPT = (
    'You are the storyteller by the fire at the Lantern Inn in Lanternfell. Tell a '
    'tale about the subject in three short sentences.'
)
TITLE_PROMPT = 'Give this tale a title of three to five words. Reply with the title only.'


@dataclass
class Context:
    model: BaseChatModel


class EveningState(TypedDict):
    subject: str
    tale: str
    title: str


def tell(state: EveningState, runtime: Runtime[Context]) -> dict:
    """Done for you."""
    asked = f'The subject: {state["subject"]}'
    reply = runtime.context.model.invoke([SystemMessage(TELL_PROMPT), HumanMessage(asked)])
    return {'tale': reply.text}


def build_storyteller() -> CompiledStateGraph:
    """Done for you. START -> tell -> END"""
    builder = StateGraph(EveningState, context_schema=Context)
    builder.add_node(tell)
    builder.add_edge(START, 'tell')
    builder.add_edge('tell', END)
    return builder.compile()


def name_tale(state: EveningState, runtime: Runtime[Context]) -> dict:
    """Done for you."""
    reply = runtime.context.model.invoke([SystemMessage(TITLE_PROMPT), HumanMessage(state['tale'])])
    return {'title': reply.text.strip()}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> storyteller -> name_tale -> END"""
    builder = StateGraph(EveningState, context_schema=Context)
    builder.add_node('storyteller', build_storyteller())
    builder.add_node(name_tale)
    builder.add_edge(START, 'storyteller')
    builder.add_edge('storyteller', 'name_tale')
    builder.add_edge('name_tale', END)
    return builder.compile()


def story_words(graph: CompiledStateGraph, start: dict, context: Context) -> Iterator[str]:
    """Yield the storyteller's words as they're written, and nothing else.

    Stream the graph from start, with context=context,
    stream_mode='messages', subgraphs=True and version='v2'. Each part's
    'data' is (chunk, metadata), as in week 9: part['data'][0] is the chunk.

    Yield chunk.text only for a part from inside the storyteller: its
    namespace, part['ns'], isn't empty, and its first part starts with
    'storyteller:'. The title comes from the parent, whose namespace is
    empty, so it's left out."""
    parts = graph.stream(
        start, context=context, stream_mode='messages', subgraphs=True, version='v2'
    )
    for part in parts:
        chunk = part['data'][0]
        if part['ns'] and part['ns'][0].startswith('storyteller:'):
            yield chunk.text


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    subject = input('What should the tale be about? ').strip() or 'the Hedge Maze'
    print()
    for word in story_words(graph, {'subject': subject}, context):
        print(word, end='', flush=True)

    print()


if __name__ == '__main__':
    main()
