"""Day 2, exercise 1: the fortune teller.

Madame Vell reads your fortune in the smoke, and she likes to take her
time. Her words should appear one by one, as she speaks them.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from collections.abc import Iterator
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

MAX_QUESTIONS = 3
FORTUNE_PROMPT = (
    'You are Madame Vell, the fortune teller of Lanternfell. Answer the question with a '
    'mysterious fortune, in two or three sentences.'
)


@dataclass
class Context:
    model: BaseChatModel


def read_fortune(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Done for you. An ordinary model call."""
    fortune = runtime.context.model.invoke([SystemMessage(FORTUNE_PROMPT)] + state['messages'])
    return {'messages': [fortune]}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> read_fortune -> END."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(read_fortune)
    builder.add_edge(START, 'read_fortune')
    builder.add_edge('read_fortune', END)
    return builder.compile()


def foretell(graph: CompiledStateGraph, question: str, context: Context) -> Iterator[str]:
    """Yield the fortune, piece by piece, as the model writes it.

    Stream the graph from {'messages': [HumanMessage(question)]}, with
    context=context and stream_mode='messages'. Each part is a pair:
    (chunk, metadata). Yield chunk.text for each one, but skip any piece
    whose text is empty."""
    start = {'messages': [HumanMessage(question)]}
    for chunk, metadata in graph.stream(start, context=context, stream_mode='messages'):
        if chunk.text:
            yield chunk.text


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    print('Ask Madame Vell a question, like: will I find the lost ring?')
    print('Press Enter on an empty line to leave.\n')
    for asked in range(MAX_QUESTIONS):
        question = input('You ask: ').strip()
        if not question:
            break

        print('Madame Vell: ', end='', flush=True)
        for piece in foretell(graph, question, context):
            print(piece, end='', flush=True)

        print('\n')


if __name__ == '__main__':
    main()
