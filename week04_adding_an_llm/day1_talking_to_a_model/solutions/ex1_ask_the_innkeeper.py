"""Day 1, exercise 1: ask the innkeeper. (Reference solution)

Build the messages for a question to an innkeeper, then send them.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from lanternfell.llm import get_model

SYSTEM_PROMPT = 'You are {name}, the innkeeper of the Sleeping Fox. Answer in one short sentence.'


def build_messages(name: str, question: str) -> list[BaseMessage]:
    """Return two messages:

    1. a SystemMessage: SYSTEM_PROMPT with {name} filled in
       (use SYSTEM_PROMPT.format(name=name))
    2. a HumanMessage holding the question
    """
    return [SystemMessage(SYSTEM_PROMPT.format(name=name)), HumanMessage(question)]


def ask(model: BaseChatModel, name: str, question: str) -> str:
    """Send build_messages(name, question) to the model, and return the
    text of its reply."""
    reply = model.invoke(build_messages(name, question))
    return reply.text


if __name__ == '__main__':
    print(ask(get_model(), 'Brom', 'What is the best thing on the menu?'))
