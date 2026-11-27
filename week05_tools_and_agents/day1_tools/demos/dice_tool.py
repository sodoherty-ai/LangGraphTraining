"""Day 1 demo: a tool.

Run it from this day's folder. It doesn't need .env:
    uv run demos/dice_tool.py

The numbered comments match the lesson.
"""

import random

from langchain.tools import tool


# 1. @tool turns an ordinary function into a tool. The name, the type
#    hints and the docstring become a description the model reads.
@tool
def roll_dice(sides: int, count: int = 1) -> list[int]:
    """Roll dice and return each result. sides is how many sides each die
    has, like 6 or 20. count is how many dice to roll."""
    return [random.randint(1, sides) for _ in range(count)]


if __name__ == '__main__':
    # 2. This is what the model is shown: a name, a description, and the
    #    arguments with their types. Not your code.
    print('Name:       ', roll_dice.name)
    print('Description:', roll_dice.description)
    print('Arguments:  ', roll_dice.args)

    # 3. You can still run it yourself. A tool takes its arguments as a dict.
    print('Rolled:     ', roll_dice.invoke({'sides': 20, 'count': 2}))
