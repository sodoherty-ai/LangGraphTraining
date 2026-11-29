"""Day 2, exercise 1: predict the output. (Reference solution)

Read the graph below WITHOUT running it, then fill in PREDICTION at the
bottom of the file.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

START_STATE = {'value': 3, 'history': ['input'], 'label': 'start'}


class CalcState(TypedDict):
    value: int
    history: list[str]
    label: str


def double(state: CalcState) -> dict:
    return {
        'value': state['value'] * 2,
        'history': state['history'] + ['double'],
    }


def add_ten(state: CalcState) -> dict:
    return {
        'value': state['value'] + 10,
        'history': ['add_ten'],
    }


def check(state: CalcState) -> dict:
    if state['value'] > 100:
        return {'label': 'big'}

    return {}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(CalcState)
    builder.add_sequence([double, add_ten, check])
    builder.add_edge(START, 'double')
    builder.add_edge('check', END)
    return builder.compile()


# double:  value 3 -> 6, history ['input'] -> ['input', 'double'].
# add_ten: value 6 -> 16, and history is REPLACED with ['add_ten'] (rule 2).
# check:   16 is not over 100, so it returns {} and label stays 'start' (rule 4).
PREDICTION = {
    'value': 16,
    'history': ['add_ten'],
    'label': 'start',
}
