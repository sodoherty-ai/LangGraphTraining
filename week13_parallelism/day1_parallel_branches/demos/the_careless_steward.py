"""Day 1 demo: the careless steward.

Run it from this day's folder:
    uv run demos/the_careless_steward.py

The cook and the baker work at the same time, and both write to dishes.
This time dishes has a reducer that keeps only the newest write. There's
no error, but a dish goes missing.
"""

from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


# 4. A reducer that keeps only the newest write. Fine for one writer, not for two at once.
def keep_last(old: list[str], new: list[str]) -> list[str]:
    return new


class FeastState(TypedDict):
    dishes: Annotated[list[str], keep_last]


def cook(state: FeastState) -> dict:
    return {'dishes': ['roast boar']}


def bake(state: FeastState) -> dict:
    return {'dishes': ['honey bread']}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(FeastState)
    builder.add_node('cook', cook)
    builder.add_node('bake', bake)
    builder.add_edge(START, 'cook')
    builder.add_edge(START, 'bake')
    builder.add_edge('cook', END)
    builder.add_edge('bake', END)
    return builder.compile()


def main() -> None:
    result = build_graph().invoke({'dishes': []})
    print(f'Two dishes were made. The steward has: {result["dishes"]}')


if __name__ == '__main__':
    main()
