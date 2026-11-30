"""Day 4, exercise 1: the smithy. (Reference solution)

The smith's apprentice is an agent that forges whatever customers ask
for. Cheap work goes ahead, but anything costly needs the customer's yes
first.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

from lanternfell.llm import get_model
from lanternfell.show import run_and_show

SYSTEM_PROMPT = (
    "You are the smith's apprentice in Lanternfell. Use forge to make what the customer "
    'asks for, one item at a time. Answer in one or two short sentences.'
)
PRICES = {'nail': 1, 'horseshoe': 5, 'dagger': 25, 'sword': 40, 'shield': 30}
ASK_ABOVE = 20
MAX_TURNS = 5


@tool
def forge(item: str) -> str:
    """Forge one item for the customer, like a horseshoe or a sword."""

    # The docstring above is for the model, so your instructions are here.
    #
    # If the item isn't in PRICES, return
    #     f'The smith does not make a {item}.'
    # If its price is more than ASK_ABOVE, ask the customer first with
    #     interrupt(f'A {item} costs {price} gold. Shall the smith forge it?')
    # and unless the answer is 'yes', return
    #     f'The customer changed their mind. No {item} was forged.'
    # Otherwise, return f'The smith forges a {item} for {price} gold.'
    if item not in PRICES:
        return f'The smith does not make a {item}.'

    price = PRICES[item]
    if price > ASK_ABOVE:
        answer = interrupt(f'A {item} costs {price} gold. Shall the smith forge it?')
        if answer != 'yes':
            return f'The customer changed their mind. No {item} was forged.'

    return f'The smith forges a {item} for {price} gold.'


def build_agent(model: BaseChatModel, checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Make the agent with create_agent(): the model, [forge], the
    SYSTEM_PROMPT, and the checkpointer."""
    return create_agent(model, [forge], system_prompt=SYSTEM_PROMPT, checkpointer=checkpointer)


if __name__ == '__main__':
    agent = build_agent(get_model(), InMemorySaver())
    config = {'configurable': {'thread_id': 'customer-1'}}
    print('Talk to the apprentice, for example: A sword, please.')
    print(f'Press Enter on an empty line to leave. The smithy closes after {MAX_TURNS} turns.\n')
    for turn in range(MAX_TURNS):
        request = input('You say: ').strip()
        if not request:
            break
        start = {'messages': [HumanMessage(request)]}
        result = run_and_show(agent, start, name='Apprentice', config=config)
        while '__interrupt__' in result:
            answer = input(f'\n{result['__interrupt__'][0].value} (yes or no) ').strip().lower()
            result = run_and_show(agent, Command(resume=answer), name='Apprentice', config=config)
        print()
