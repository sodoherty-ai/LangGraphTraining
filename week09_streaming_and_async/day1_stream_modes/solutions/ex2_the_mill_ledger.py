"""Day 1, exercise 2: the mill ledger.

The miller keeps a ledger of the harvest: everything the workers called
out along the way, and how the sacks stood at the end. One stream gives
both, if you ask for two modes at once.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime


class Harvest(TypedDict):
    sheaves: int
    grain: int
    flour: int


def reap(state: Harvest, runtime: Runtime) -> dict:
    """Done for you."""
    runtime.stream_writer('Reaping the north field.')
    return {'sheaves': 30}


def thresh(state: Harvest, runtime: Runtime) -> dict:
    """Done for you. Every sheaf gives two sacks of grain."""
    runtime.stream_writer(f'Threshing {state["sheaves"]} sheaves.')
    return {'grain': state['sheaves'] * 2}


def mill(state: Harvest, runtime: Runtime) -> dict:
    """Done for you. The grain is milled, and becomes flour."""
    runtime.stream_writer(f'Milling {state["grain"]} sacks of grain.')
    return {'grain': 0, 'flour': state['grain']}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> reap -> thresh -> mill -> END."""
    builder = StateGraph(Harvest)
    builder.add_node(reap)
    builder.add_node(thresh)
    builder.add_node(mill)
    builder.add_edge(START, 'reap')
    builder.add_edge('reap', 'thresh')
    builder.add_edge('thresh', 'mill')
    builder.add_edge('mill', END)
    return builder.compile()


def follow(graph: CompiledStateGraph, start: dict) -> tuple[list[str], dict]:
    """Run the graph once, and return (called_out, final).

    Stream it from start with stream_mode=['custom', 'values'] and
    version='v2'. Each part is a dict, with the mode in part['type'] and
    what it sent in part['data'].
    - called_out is the data of every 'custom' part, in order.
    - final is the state at the end: the data of the last 'values' part."""
    called_out, final = [], start
    for part in graph.stream(start, stream_mode=['custom', 'values'], version='v2'):
        if part['type'] == 'custom':
            called_out.append(part['data'])
        elif part['type'] == 'values':
            final = part['data']

    return called_out, final


def main() -> None:
    called_out, final = follow(build_graph(), {'sheaves': 0, 'grain': 0, 'flour': 0})
    print('The ledger')
    for line in called_out:
        print(f'  {line}')

    print('  At the end:', final)


if __name__ == '__main__':
    main()
