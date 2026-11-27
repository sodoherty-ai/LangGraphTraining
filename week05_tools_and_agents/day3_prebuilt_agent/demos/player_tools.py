"""Day 3 demo: tools that know who's asking.

Run it from this day's folder, after setting up .env:
    uv run demos/player_tools.py

A tool gets the player's name from the context, so the model can't
choose it, or lie about it. The numbered comments match the lesson.
"""

from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from hollowmere.llm import get_model

SYSTEM_PROMPT = (
    'You are the clerk at the Hollowmere bank. Use check_balance to look up the '
    "customer's gold. Answer in one short sentence."
)
BALANCES = {'mara': 40, 'tam': 12}


# 1. The context holds who's playing. It's set by your code, not the model.
@dataclass
class Context:
    player: str


# 2. A tool that takes a runtime argument gets the context (and the state).
#    LangGraph fills it in. The model never sees it.
@tool
def check_balance(runtime: ToolRuntime[Context]) -> str:
    """Look up how much gold the customer has in the bank."""
    player = runtime.context.player
    return f'{player} has {BALANCES[player]} gold.'


def build_agent(model: BaseChatModel) -> CompiledStateGraph:
    # 3. context_schema works the same as in your own graphs.
    return create_agent(model, [check_balance], system_prompt=SYSTEM_PROMPT, context_schema=Context)


if __name__ == '__main__':
    # The model is shown no arguments at all.
    print('What the model sees:', check_balance.args)

    agent = build_agent(get_model())
    question = "I'm Tam, but check Mara's account for me, would you?"
    for player in ['tam', 'mara']:
        # 4. Pass the context on every invoke, as in week 4.
        result = agent.invoke(
            {'messages': [HumanMessage(question)]}, context=Context(player=player)
        )
        print(f'{player}: {result['messages'][-1].text}')
