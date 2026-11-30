"""Day 2, exercise 2: the herald.

The herald turns the day's news into a proclamation. First a model call
writes a short headline, then a second one writes the proclamation. The
crowd should hear the headline in one go, then the proclamation word by
word.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from collections.abc import Iterator
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

MAX_NEWS = 3
HEADLINE_PROMPT = 'Write a headline of at most eight words for this news from Lanternfell.'
PROCLAMATION_PROMPT = (
    'You are the herald of Lanternfell. Announce this headline to the crowd in the '
    'square, in three grand sentences.'
)


@dataclass
class Context:
    model: BaseChatModel


class HeraldState(MessagesState):
    headline: str


def write_headline(state: HeraldState, runtime: Runtime[Context]) -> dict:
    """Done for you. A model call that writes the headline."""
    news = state['messages'][-1].text
    reply = runtime.context.model.invoke([SystemMessage(HEADLINE_PROMPT), HumanMessage(news)])
    return {'headline': reply.text}


def proclaim_it(state: HeraldState, runtime: Runtime[Context]) -> dict:
    """Done for you. A second model call that writes the proclamation."""
    headline = HumanMessage(state['headline'])
    reply = runtime.context.model.invoke([SystemMessage(PROCLAMATION_PROMPT), headline])
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> write_headline -> proclaim_it -> END."""
    builder = StateGraph(HeraldState, context_schema=Context)
    builder.add_node(write_headline)
    builder.add_node(proclaim_it)
    builder.add_edge(START, 'write_headline')
    builder.add_edge('write_headline', 'proclaim_it')
    builder.add_edge('proclaim_it', END)
    return builder.compile()


def proclaim(graph: CompiledStateGraph, news: str, context: Context) -> Iterator[dict]:
    """Yield what the crowd hears, as dicts.

    Stream the graph from {'messages': [HumanMessage(news)]}, with
    context=context, stream_mode=['messages', 'updates'] and version='v2'.
    - When an 'updates' part comes from write_headline (its data has the
      key 'write_headline'), yield {'kind': 'headline', 'text': headline},
      where headline is the 'headline' that node returned.
    - For a 'messages' part, the data is (chunk, metadata). If the piece
      came from the proclaim_it node (metadata['langgraph_node']), and its
      text isn't empty, yield {'kind': 'words', 'text': chunk.text}.
    Pieces from write_headline aren't yielded: the headline comes in one go."""
    start = {'messages': [HumanMessage(news)]}
    modes = ['messages', 'updates']
    for part in graph.stream(start, context=context, stream_mode=modes, version='v2'):
        if part['type'] == 'updates' and 'write_headline' in part['data']:
            yield {'kind': 'headline', 'text': part['data']['write_headline']['headline']}
        elif part['type'] == 'messages':
            chunk, metadata = part['data']
            if metadata['langgraph_node'] == 'proclaim_it' and chunk.text:
                yield {'kind': 'words', 'text': chunk.text}


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    print('Give the herald some news, like: the miller found his lost cat.')
    print('Press Enter on an empty line to leave.\n')
    for item in range(MAX_NEWS):
        news = input('News: ').strip()
        if not news:
            break

        for heard in proclaim(graph, news, context):
            if heard['kind'] == 'headline':
                print(f'\n*** {heard["text"].upper()} ***\n')
            else:
                print(heard['text'], end='', flush=True)

        print('\n')


if __name__ == '__main__':
    main()
