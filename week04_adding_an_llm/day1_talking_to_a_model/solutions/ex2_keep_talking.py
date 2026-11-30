"""Day 1, exercise 2: keep talking. (Reference solution)

The model has no memory, so you keep the history and send all of it each time.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from lanternfell.llm import get_model

SYSTEM_PROMPT = 'You are Brom, the grumpy innkeeper of the Sleeping Fox. Keep answers short.'


def start_chat() -> list[BaseMessage]:
    """Return a new history: a list holding one SystemMessage(SYSTEM_PROMPT)."""
    return [SystemMessage(SYSTEM_PROMPT)]


def say(model: BaseChatModel, history: list[BaseMessage], text: str) -> list[BaseMessage]:
    """Add what the player said to the history, get the model's reply, and
    return the new history.

    1. Make a new list: history + [HumanMessage(text)]
    2. Invoke the model with that whole list
    3. Return that list with the reply (an AIMessage) added on the end

    Don't change the history you were given. Build a new list instead.
    """
    messages = history + [HumanMessage(text)]
    reply = model.invoke(messages)
    return messages + [reply]


if __name__ == '__main__':
    model = get_model()
    history = start_chat()
    print('Talk to Brom. Type quit to stop.')
    while (text := input('> ').strip()) != 'quit':
        history = say(model, history, text)
        print('Brom:', history[-1].text)
