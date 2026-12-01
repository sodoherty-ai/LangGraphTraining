"""Day 2, exercise 1: the lamplighters.

At dusk, Grafholt sends a lamplighter down every street on the list.
Each street has its own number of lamps. Write the router that sends
the lamplighters, and the conditional edge that uses it.

    START -> dusk -> lamplighter (one for each street, at the same time) -> count -> END
                 \\-> count (when there are no streets)

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_lamplighters.py
"""

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

STREETS = {'Market Row': 6, 'Mill Lane': 3, 'Gate Street': 8, 'Chapel Walk': 4}


class LampState(TypedDict):
    streets: dict[str, int]  # each street, and how many lamps it has
    lit: Annotated[int, operator.add]
    done: Annotated[list[str], operator.add]
    summary: str


class Job(TypedDict):
    """What one lamplighter is given."""

    street: str
    lamps: int


def dusk(state: LampState) -> dict:
    print('Dusk falls on Grafholt.')
    return {}


def route_lamplighters(state: LampState) -> list[Send] | Literal['count']:
    """Send a lamplighter down every street.

    If state['streets'] is empty, return 'count'. Otherwise return a list
    with one Send('lamplighter', {...}) for each street, whose Job holds
    the street's name and its number of lamps."""
    if not state['streets']:
        return 'count'

    return [
        Send('lamplighter', {'street': street, 'lamps': lamps})
        for street, lamps in state['streets'].items()
    ]


def lamplighter(job: Job) -> dict:
    return {'lit': job['lamps'], 'done': [job['street']]}


def count(state: LampState) -> dict:
    if not state['done']:
        return {'summary': 'No streets to light tonight.'}

    streets = ', '.join(sorted(state['done']))
    return {'summary': f'{state["lit"]} lamps lit, on {streets}.'}


def build_graph() -> CompiledStateGraph:
    """The nodes and plain edges are done for you. Add the conditional
    edge from dusk, with route_lamplighters, and the list of nodes it can
    go to: ['lamplighter', 'count']."""
    builder = StateGraph(LampState)
    builder.add_node('dusk', dusk)
    builder.add_node('lamplighter', lamplighter)
    builder.add_node('count', count)
    builder.add_edge(START, 'dusk')
    builder.add_conditional_edges('dusk', route_lamplighters, ['lamplighter', 'count'])
    builder.add_edge('lamplighter', 'count')
    builder.add_edge('count', END)
    return builder.compile()


def main() -> None:
    result = build_graph().invoke({'streets': STREETS, 'lit': 0, 'done': []})
    print(result['summary'])


if __name__ == '__main__':
    main()
