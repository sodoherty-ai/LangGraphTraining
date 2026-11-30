"""Day 2 demo: the herbalist.

Run it from this day's folder:
    uv run demos/the_herbalist.py

Guests at the Lantern Inn complain of aches and colds, and the innkeeper
sends for the herbalist. The herbalist is a graph of her own, with her
own words for things: she knows herbs and brews, not guests and
complaints. A node in the inn's graph translates between the two. The
numbered comments match the lesson.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

HERB_FOR = {'headache': 'willow bark', 'cold': 'elderflower', 'sleeplessness': 'valerian'}
STEEP_MINUTES = {'willow bark': 10, 'elderflower': 5, 'valerian': 15}


class HerbalistState(TypedDict):
    # 1. The herbalist's state has nothing in common with the inn's.
    herb: str
    minutes: int
    brew: str


def gather(state: HerbalistState) -> dict:
    print(f'    herbalist: gather {state["herb"]}')
    return {'minutes': STEEP_MINUTES[state['herb']]}


def steep(state: HerbalistState) -> dict:
    print(f'    herbalist: steep it for {state["minutes"]} minutes')
    return {'brew': f'a cup of {state["herb"]} tea, steeped {state["minutes"]} minutes'}


def build_herbalist() -> CompiledStateGraph:
    builder = StateGraph(HerbalistState)
    builder.add_node(gather)
    builder.add_node(steep)
    builder.add_edge(START, 'gather')
    builder.add_edge('gather', 'steep')
    builder.add_edge('steep', END)
    return builder.compile()


class InnState(TypedDict):
    guest: str
    complaint: str
    remedy: str


def send_for_remedy(state: InnState) -> dict:
    print(f'  send_for_remedy: {state["guest"]} has a {state["complaint"]}')

    # 2. Translate in: the inn's complaint becomes the herbalist's herb.
    herb = HERB_FOR.get(state['complaint'])
    if herb is None:
        return {'remedy': 'a warm bed and a kind word'}

    # 3. Run the subgraph with invoke(), like any graph.
    result = build_herbalist().invoke({'herb': herb})

    # 4. Translate out: the herbalist's brew becomes the inn's remedy.
    return {'remedy': result['brew']}


def serve(state: InnState) -> dict:
    print(f'  serve: {state["guest"]} gets {state["remedy"]}')
    return {}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(InnState)

    # 5. send_for_remedy is an ordinary node. The herbalist is hidden inside it.
    builder.add_node(send_for_remedy)
    builder.add_node(serve)
    builder.add_edge(START, 'send_for_remedy')
    builder.add_edge('send_for_remedy', 'serve')
    builder.add_edge('serve', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()
    for guest, complaint in [('Ada', 'headache'), ('Bram', 'cold'), ('Wren', 'broken heart')]:
        print(f'{guest} comes down to the bar:')
        graph.invoke({'guest': guest, 'complaint': complaint})


if __name__ == '__main__':
    main()
