"""Day 1 demo: one round with a tool.

Run it from this day's folder, after setting up .env:
    uv run demos/one_round.py

The model asks for a tool, your code runs it, and the model uses the
result. The numbered comments match the lesson.
"""

import random

from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

from lanternfell.llm import get_model

SYSTEM_PROMPT = (
    'You are the dice keeper at the Sleeping Fox. When someone asks for a roll, '
    'use the roll_dice tool, then tell them the result in one short sentence.'
)


@tool
def roll_dice(sides: int, count: int = 1) -> list[int]:
    """Roll dice and return each result. sides is how many sides each die
    has, like 6 or 20. count is how many dice to roll."""
    return [random.randint(1, sides) for _ in range(count)]


if __name__ == '__main__':
    # 1. bind_tools() tells the model which tools it may ask for.
    model = get_model().bind_tools([roll_dice])

    messages = [SystemMessage(SYSTEM_PROMPT), HumanMessage('Roll two twenty-sided dice for me.')]
    reply = model.invoke(messages)

    # 2. The model doesn't run anything. It replies with a request: which
    #    tool, and what arguments. Its text is often empty.
    print('Tool calls:', reply.tool_calls)

    # 3. Your code runs the tool. Invoking a tool with a tool call gives
    #    back a ToolMessage, holding the result and the call's id.
    messages.append(reply)
    for call in reply.tool_calls:
        result = roll_dice.invoke(call)
        print('Result:    ', repr(result))
        messages.append(result)

    # 4. Send everything back, and the model answers using the result.
    final = model.invoke(messages)
    print('Reply:     ', final.text)
