"""Day 3, exercise 2: the bank.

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


# TODO: make this a tool
def check_balance(runtime: ToolRuntime[Context]) -> str:
    """Look up how much gold the customer has in the bank."""

    # TODO: a tool's docstring is for the model, so your instructions are here.
    # For the player in the context (runtime.context.player), return
    #     '<player> has <gold> gold.'
    return ''


# TODO: make this a tool
def withdraw(amount: int, runtime: ToolRuntime[Context]) -> str:
    """Take gold out of the customer's account. amount is how much gold."""

    # TODO: for the player in the context:
    # If amount is more than their balance, change nothing, and return
    #     'Not enough gold. <player> has <gold> gold.'
    # Otherwise take amount off their balance in BALANCES, and return
    #     'Withdrew <amount> gold. <player> has <gold> gold left.'
    return ''


def build_agent(model: BaseChatModel) -> CompiledStateGraph:
    """Return create_agent() with the model, the two tools, CLERK_PROMPT as
    the system_prompt, and context_schema=Context."""

    # TODO
    return None


if __name__ == '__main__':
    agent = build_agent(get_model())
    question = 'Take 30 gold out of my account, please.'
    for player in ['tam', 'mara']:
        print(f'--- {player} ---')
        run_and_show(agent, {'messages': [HumanMessage(question)]}, context=Context(player))
