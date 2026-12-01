"""Day 1 demo: the librarian.

Run it from this day's folder, after setting up .env:
    uv run demos/the_librarian.py

The librarian of Grafholt, a model with a tool, finds books for
visitors. A Tracer watches every step of each visit: the nodes, the
model calls and the tool calls, how long each took, and the tokens they
used. Then it saves the visits to traces.jsonl. The numbered comments
match the lesson.
"""

from dataclasses import dataclass
from typing import Literal

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from grafholt.llm import get_model
from grafholt.tracing import Tracer

TRACE_FILE = 'traces.jsonl'
LIBRARIAN_PROMPT = (
    'You are the librarian of Grafholt. Use the find_book tool to look up any book a '
    'visitor asks about, then answer in one short, friendly sentence.'
)
SHELVES = {
    'herbs of the whispering wood': 'shelf 3, by the window',
    'one hundred pies': 'shelf 7, near the fire',
}


@tool
def find_book(title: str) -> str:
    """Find where a book is kept. title is the book's title."""
    return SHELVES.get(title.strip().lower(), 'not in the library')


TOOLS = [find_book]


@dataclass
class Context:
    model: BaseChatModel


def librarian(state: MessagesState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(LIBRARIAN_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def route_after_librarian(state: MessagesState) -> Literal['tools', '__end__']:
    if state['messages'][-1].tool_calls:
        return 'tools'

    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(librarian)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'librarian')
    builder.add_conditional_edges('librarian', route_after_librarian)
    builder.add_edge('tools', 'librarian')
    return builder.compile()


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())

    # 1. A Tracer is a callback handler. Pass it in the config, and it hears every step.
    tracer = Tracer()
    visits = [('Brin', 'Where is Herbs of the Whispering Wood?'), ('Wren', 'Do you have Pie Wars?')]
    for visitor, question in visits:
        # 2. run_name, tags and metadata label the run, so you can find it later.
        config = {
            'callbacks': [tracer],
            'run_name': 'library visit',
            'tags': ['library'],
            'metadata': {'visitor': visitor},
        }
        result = graph.invoke({'messages': [HumanMessage(question)]}, config, context=context)
        print(f'{visitor}: {question}\nLibrarian: {result["messages"][-1].text}\n')

    # 3. The trace, as a tree: every node, model call and tool call, with times and tokens.
    tracer.print_tree()

    # 4. Saved as JSON lines, one visit a line, for tomorrow.
    tracer.save(TRACE_FILE)
    print(f'\nSaved {len(tracer.roots())} visits to {TRACE_FILE}.')


if __name__ == '__main__':
    main()
