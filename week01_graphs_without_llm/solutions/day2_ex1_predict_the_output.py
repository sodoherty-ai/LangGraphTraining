"""Day 2, exercise 1: predict the output. (Reference solution)

Why:
- `double` sees value=3 and writes 6. It builds its history list from the
  old one, so history becomes ["input", "double"].
- `add_ten` sees the UPDATED value 6 (a node sees the state as it is when
  it runs, not the original input) and writes 16. It returns a brand new
  list for history, and by default a write REPLACES the old value. So
  history becomes ["add_ten"]. Week 2 shows how reducers change this.
- `check` returns {} because 16 is not > 100. An empty dict means
  "no changes", so label keeps its input value.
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

PREDICTION = {
    "value": 16,
    "history": ["add_ten"],
    "label": "start",
}
