"""Day 1, exercise 2: build a whole graph yourself. (Reference solution)

This time nothing is wired up. You write the node AND the graph.

Your task
---------
Build a one-node graph that converts Celsius to Fahrenheit.

    build_graph().invoke({'celsius': 100})  ->  {'celsius': 100, 'fahrenheit': 212.0}

The formula is: fahrenheit = celsius * 9 / 5 + 32

Steps
-----
1. Fill in `convert`. It reads state['celsius'] and returns
   {'fahrenheit': <the answer>}.
2. Fill in `build_graph`. Follow the same four moves as the day 1 demo:
     a. builder = StateGraph(TemperatureState)
     b. builder.add_node('convert', convert)
     c. add an edge from START to 'convert', and from 'convert' to END
     d. return builder.compile()
   The node MUST be called 'convert'. The tests look for that name.

Check your work (from this day's folder)
----------------------------------------
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TemperatureState(TypedDict):
    celsius: float
    fahrenheit: float


def convert(state: TemperatureState) -> dict:
    return {'fahrenheit': state['celsius'] * 9 / 5 + 32}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(TemperatureState)
    builder.add_node('convert', convert)
    builder.add_edge(START, 'convert')
    builder.add_edge('convert', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()
    for c in (0, 37, 100, -40):
        print(graph.invoke({'celsius': c}))


if __name__ == '__main__':
    main()
