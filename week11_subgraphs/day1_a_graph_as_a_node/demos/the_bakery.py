"""Day 1 demo: the bakery.

Run it from this day's folder:
    uv run demos/the_bakery.py

Market day in Lanternfell. The baker's work, mixing, kneading and baking,
is a graph of its own. The market day graph uses it as one node, called
bake, between opening the stall and selling the bread. Each step prints
as it runs. The numbered comments match the lesson.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

FLOUR_PER_LOAF = 2
LOAF_PRICE = 3


class BakeryState(TypedDict):
    # 1. The bakery's own state. flour and loaves are in the market day's
    #    state too, so they're shared. dough is the bakery's alone.
    flour: int
    dough: int
    loaves: int


def mix(state: BakeryState) -> dict:
    dough = state['flour'] // FLOUR_PER_LOAF
    print(f'  bake: mix {dough * FLOUR_PER_LOAF} sacks of flour into {dough} lumps of dough')
    return {'flour': state['flour'] - dough * FLOUR_PER_LOAF, 'dough': dough}


def knead(state: BakeryState) -> dict:
    print(f'  bake: knead {state["dough"]} lumps of dough')
    return {}


def bake_loaves(state: BakeryState) -> dict:
    print(f'  bake: bake {state["dough"]} loaves')
    return {'loaves': state['loaves'] + state['dough'], 'dough': 0}


def build_bakery() -> CompiledStateGraph:
    builder = StateGraph(BakeryState)
    builder.add_node(mix)
    builder.add_node(knead)
    builder.add_node(bake_loaves)
    builder.add_edge(START, 'mix')
    builder.add_edge('mix', 'knead')
    builder.add_edge('knead', 'bake_loaves')
    builder.add_edge('bake_loaves', END)
    return builder.compile()


class MarketState(TypedDict):
    flour: int
    loaves: int
    gold: int


def open_stall(state: MarketState) -> dict:
    print(f'open_stall: {state["flour"]} sacks of flour, {state["gold"]} gold in the till')
    return {}


def sell(state: MarketState) -> dict:
    earned = state['loaves'] * LOAF_PRICE
    print(f'sell: {state["loaves"]} loaves for {earned} gold')
    return {'loaves': 0, 'gold': state['gold'] + earned}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MarketState)
    builder.add_node(open_stall)

    # 2. A compiled graph is a node like any other. Give it a name, and
    #    wire it up with ordinary edges.
    builder.add_node('bake', build_bakery())
    builder.add_node(sell)
    builder.add_edge(START, 'open_stall')
    builder.add_edge('open_stall', 'bake')
    builder.add_edge('bake', 'sell')
    builder.add_edge('sell', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()

    # 3. xray=True opens up the subgraphs, so their nodes show as
    #    'bake:mix' and so on.
    print('The nodes, with the bakery opened up:')
    for name in graph.get_graph(xray=True).nodes:
        if not name.startswith('__'):
            print(f'  {name}')

    print()
    result = graph.invoke({'flour': 7, 'loaves': 0, 'gold': 3})

    # 4. dough never comes back out: the market day's state has no dough key.
    print(f'\nAt the end of the day: {result}')

    # 5. The bakery is a whole graph, so it runs on its own too.
    print(f'\nThe bakery on its own: {build_bakery().invoke({"flour": 4, "loaves": 0})}')


if __name__ == '__main__':
    main()
