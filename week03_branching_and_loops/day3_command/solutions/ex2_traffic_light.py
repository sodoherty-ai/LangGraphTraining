"""Day 3, exercise 2: a traffic light. (Reference solution)

A traffic light changes colour a set number of times, then the graph
stops. One node does it all, and loops by sending itself back to itself:

    START -> change_light -> change_light -> ... -> END

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

NEXT_COLOUR = {'green': 'amber', 'amber': 'red', 'red': 'green'}


class LightState(TypedDict, total=False):
    light: str
    changes: int
    max_changes: int
    history: Annotated[list[str], operator.add]


def change_light(state: LightState) -> Command[Literal['change_light', '__end__']]:
    """Change to the next colour, and decide whether to go round again.

    The new colour is NEXT_COLOUR[state['light']]. Return a Command that:
      - sets light to the new colour
      - adds 1 to changes
      - adds the new colour to history (history has a reducer)
      - goes to END if changes has now reached max_changes,
        otherwise goes to 'change_light' again
    """
    colour = NEXT_COLOUR[state['light']]
    changes = state['changes'] + 1
    update = {'light': colour, 'changes': changes, 'history': [colour]}
    if changes >= state['max_changes']:
        return Command(update=update, goto=END)

    return Command(update=update, goto='change_light')


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(LightState)
    builder.add_node(change_light)
    builder.add_edge(START, 'change_light')
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'light': 'green', 'changes': 0, 'max_changes': 4}))
