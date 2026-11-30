"""Day 4 demo: the careful bank.

Run it from this day's folder, after setting up .env:
    uv run demos/careful_bank.py

The bank's agent can look up your gold and take it out. Taking out more
than a little needs your say so: the withdraw tool pauses the agent and
asks you first. The numbered comments match the lesson.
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
    'You are the clerk at the Lanternfell bank. Use check_balance and withdraw to '
    'help the customer. Answer in one or two short sentences.'
)
ASK_ABOVE = 20
MAX_TURNS = 5
VAULT = {'gold': 100}


@tool
def check_balance() -> str:
    """Look up how much gold the customer has in the bank."""
    return f'The customer has {VAULT['gold']} gold.'


@tool
def withdraw(amount: int) -> str:
    """Take gold out of the customer's account and give it to them."""

    # 1. Ask before doing anything that can't be taken back. Small amounts
    #    don't need asking, so the customer isn't pestered.
    if amount > ASK_ABOVE:
        answer = interrupt(f'Take {amount} gold out of your account? (yes or no)')
        if answer.strip().lower() != 'yes':
            # 5. A no is a tool result like any other. The model reads it.
            return 'The customer said no. Nothing was taken out.'

    if amount > VAULT['gold']:
        return f'There is only {VAULT['gold']} gold in the account.'

    VAULT['gold'] -= amount
    return f'Took out {amount} gold. {VAULT['gold']} gold is left.'


def build_agent(model: BaseChatModel, checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    # 2. An agent that can pause needs a checkpointer, like any graph.
    return create_agent(
        model, [check_balance, withdraw], system_prompt=SYSTEM_PROMPT, checkpointer=checkpointer
    )


if __name__ == '__main__':
    agent = build_agent(get_model(), InMemorySaver())
    config = {'configurable': {'thread_id': 'tam'}}
    print('Talk to the clerk, for example: I need 50 gold, please.')
    print(f'Press Enter on an empty line to leave. The bank closes after {MAX_TURNS} turns.\n')

    # A short conversation on one thread, so you can answer the clerk.
    for turn in range(MAX_TURNS):
        request = input('You say: ').strip()
        if not request:
            break
        # 3. The run stops inside the tools node, and returns the question.
        start = {'messages': [HumanMessage(request)]}
        result = run_and_show(agent, start, name='Clerk', config=config)
        while '__interrupt__' in result:
            answer = input(f'\nThe clerk asks: {result['__interrupt__'][0].value} ')
            # 4. Resume. Only the tools node runs again. The model isn't asked twice.
            result = run_and_show(agent, Command(resume=answer), name='Clerk', config=config)
        print()

    print(f'Gold left in the bank: {VAULT['gold']}')
