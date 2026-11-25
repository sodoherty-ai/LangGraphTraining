"""Day 1 demo: the smallest useful graph.

Run it from this day's folder:
    uv run demos/hello_graph.py
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


# 1. State: the shared data every node can read and update.
class GreetingState(TypedDict):
    name: str
    greeting: str


# 2. Nodes: plain functions. They receive the current state and return
#    a dict with ONLY the keys they want to change.
def make_greeting(state: GreetingState) -> dict:
    return {'greeting': f'Hello, {state['name']}!'}


def build_graph() -> CompiledStateGraph:
    # 3. Wire it up.
    builder = StateGraph(GreetingState)
    builder.add_node('make_greeting', make_greeting)
    builder.add_edge(START, 'make_greeting')
    builder.add_edge('make_greeting', END)

    # 4. Compile. The builder is a blueprint; the compiled graph is what runs.
    return builder.compile()


def main() -> None:
    # 5. Run it.
    graph = build_graph()
    result = graph.invoke({'name': 'Ada'})
    print(result)
    # {'name': 'Ada', 'greeting': 'Hello, Ada!'}


if __name__ == '__main__':
    main()
