"""Day 1, exercise 1: welcome to Hollowmere. (Reference solution)

The graph is already built for you. Only the node is missing. The
instructions are in the welcome() function below.

Check your work, from this day's folder:
    uv run pytest -k ex1
Or run this file to see the output:
    uv run exercises/ex1_welcome.py
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class WelcomeState(TypedDict):
    name: str
    greeting: str


def welcome(state: WelcomeState) -> dict:
    """Greet the player by name.

    With {'name': 'Ada'} the graph should return:
        {'name': 'Ada', 'greeting': 'Welcome to Hollowmere, Ada!'}

    1. Read the name out of the state:   state['name']
    2. Build the greeting string with an f-string.
    3. Return a dict with ONE key, 'greeting', holding that string.
       (Remember: a node returns only what it changes.)
    """
    return {'greeting': f'Welcome to Hollowmere, {state['name']}!'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(WelcomeState)
    builder.add_node('welcome', welcome)
    builder.add_edge(START, 'welcome')
    builder.add_edge('welcome', END)
    return builder.compile()


def main() -> None:
    print(build_graph().invoke({'name': 'Ada'}))


if __name__ == '__main__':
    main()
