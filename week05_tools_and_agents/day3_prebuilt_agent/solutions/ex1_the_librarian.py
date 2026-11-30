"""Day 3, exercise 1: the librarian. (Reference solution)

Build an agent with create_agent() instead of by hand.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from lanternfell.llm import get_model
from lanternfell.show import run_and_show

LIBRARIAN_PROMPT = (
    'You are Quill, the librarian of Lanternfell. Use find_books to search the shelves, '
    'and only recommend books it finds. Answer in one or two sentences.'
)
BOOKS = {
    'dragons': ['Scales and Tales', 'A Field Guide to Wyrms'],
    'herbs': ['The Green Shelf'],
    'history': ['Lanternfell: The First Thousand Years'],
}


@tool
def find_books(topic: str) -> list[str]:
    """Find books on the library's shelves about one topic, like dragons,
    herbs or history. Returns the titles, or an empty list."""
    return BOOKS.get(topic.lower(), [])


def build_agent(model: BaseChatModel) -> CompiledStateGraph:
    """Return create_agent() with the model, a list holding find_books,
    and LIBRARIAN_PROMPT as the system_prompt."""
    return create_agent(model, [find_books], system_prompt=LIBRARIAN_PROMPT)


if __name__ == '__main__':
    agent = build_agent(get_model())
    question = 'Have you got anything on dragons?'
    run_and_show(agent, {'messages': [HumanMessage(question)]}, name='Quill')
