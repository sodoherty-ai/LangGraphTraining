"""Day 1, exercise 2: build a whole graph yourself. (Reference solution)

This time nothing is wired up. You write the node AND the graph: a
one-node graph that converts Celsius to Fahrenheit. Start with convert(),
then build_graph(). Each has its instructions.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TemperatureState(TypedDict):
    celsius: float
    fahrenheit: float


def convert(state: TemperatureState) -> dict:
    """Convert state['celsius'] to Fahrenheit.

    The formula is: fahrenheit = celsius * 9 / 5 + 32

    Read state['celsius'] and return {'fahrenheit': <the answer>}.
    """
    return {'fahrenheit': state['celsius'] * 9 / 5 + 32}


def build_graph() -> CompiledStateGraph:
    """Wire convert() into a graph and return the COMPILED graph.

        build_graph().invoke({'celsius': 100})  ->  {'celsius': 100, 'fahrenheit': 212.0}

    Follow the same four moves as the day 1 demo:
      1. builder = StateGraph(TemperatureState)
      2. builder.add_node('convert', convert)
      3. add an edge from START to 'convert', and from 'convert' to END
      4. return builder.compile()

    The node MUST be called 'convert'. The tests look for that name.
    """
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
