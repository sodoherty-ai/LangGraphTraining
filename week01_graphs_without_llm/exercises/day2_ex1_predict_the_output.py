"""Day 2, exercise 1: predict the output.

Read the graph below WITHOUT running it. Fill in PREDICTION with the exact
dict you expect graph.invoke(START_STATE) to return. Then run the tests.

    uv run pytest week01_graphs_without_llm -k day2_ex1

No peeking with print() first. The point is to check your mental model of
how state flows. If you get it wrong, work out why before moving on.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class CalcState(TypedDict):
    value: int
    history: list[str]
    label: str


def double(state: CalcState) -> dict:
    return {
        "value": state["value"] * 2,
        "history": state["history"] + ["double"],
    }


def add_ten(state: CalcState) -> dict:
    return {
        "value": state["value"] + 10,
        "history": ["add_ten"],
    }


def check(state: CalcState) -> dict:
    if state["value"] > 100:
        return {"label": "big"}
    return {}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(CalcState)
    builder.add_sequence([double, add_ten, check])
    builder.add_edge(START, "double")
    builder.add_edge("check", END)
    return builder.compile()


START_STATE = {"value": 3, "history": ["input"], "label": "start"}

# TODO: replace None with your prediction.
PREDICTION = None
