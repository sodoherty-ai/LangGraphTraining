"""Day 3 demo: the prebuilt agent.

Run it from this day's folder, after setting up .env:
    uv run demos/prebuilt_agent.py

Yesterday's dice keeper, in one call to create_agent(). The numbered
comments match the lesson.
"""

import random

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from lanternfell.llm import get_model
from lanternfell.show import run_and_show

SYSTEM_PROMPT = (
    'You are the dice keeper at the Sleeping Fox. Use the roll_dice tool for every roll, '
    'one roll at a time. When you are done, sum up the rolls in one short sentence.'
)


@tool
def roll_dice(sides: int) -> int:
    """Roll one die and return the result. sides is how many sides it has,
    like 6 or 20."""
    return random.randint(1, sides)


# 1. create_agent() builds the whole loop: a model node, a tools node, and
#    the router between them. It takes the model when it's built, so the
#    model is an argument here, and tests can pass in a fake.
def build_agent(model: BaseChatModel) -> CompiledStateGraph:
    return create_agent(model, [roll_dice], system_prompt=SYSTEM_PROMPT)


if __name__ == '__main__':
    agent = build_agent(get_model())

    # 2. It's an ordinary compiled graph. Draw it, and it's yesterday's loop.
    print(agent.get_graph().draw_mermaid())

    # 3. It takes messages in, and gives them back, like any chat graph.
    question = 'Roll a d20. If it comes up under 10, roll it again. Then tell me how I did.'
    #    run_and_show() runs it and prints each step, as yesterday.
    run_and_show(agent, {'messages': [HumanMessage(question)]})
