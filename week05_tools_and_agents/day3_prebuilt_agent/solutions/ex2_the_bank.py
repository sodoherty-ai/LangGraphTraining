"""Day 3, exercise 2: the bank. (Reference solution)

Tools that get the player from the context, so a customer can only ever
reach their own account.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from lanternfell.llm import get_model
from lanternfell.show import run_and_show

CLERK_PROMPT = (
    'You are the clerk at the Lanternfell bank. Use check_balance to look up the '
    "customer's gold, and withdraw to take gold out. Answer in one short sentence."
)
BALANCES = {'mara': 40, 'tam': 12}


@dataclass
class Context:
    player: str


@tool
def check_balance(runtime: ToolRuntime[Context]) -> str:
    """Look up how much gold the customer has in the bank."""
    player = runtime.context.player
    return f'{player} has {BALANCES[player]} gold.'


@tool
def withdraw(amount: int, runtime: ToolRuntime[Context]) -> str:
    """Take gold out of the customer's account. amount is how much gold."""
    player = runtime.context.player
    if amount > BALANCES[player]:
        return f'Not enough gold. {player} has {BALANCES[player]} gold.'

    BALANCES[player] -= amount
    return f'Withdrew {amount} gold. {player} has {BALANCES[player]} gold left.'


def build_agent(model: BaseChatModel) -> CompiledStateGraph:
    """Return create_agent() with the model, the two tools, CLERK_PROMPT as
    the system_prompt, and context_schema=Context."""
    return create_agent(
        model, [check_balance, withdraw], system_prompt=CLERK_PROMPT, context_schema=Context
    )


if __name__ == '__main__':
    agent = build_agent(get_model())
    question = 'Take 30 gold out of my account, please.'
    for player in ['tam', 'mara']:
        print(f'--- {player} ---')
        run_and_show(agent, {'messages': [HumanMessage(question)]}, context=Context(player))
