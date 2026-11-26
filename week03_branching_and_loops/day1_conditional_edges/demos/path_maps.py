"""Day 1 demo: path maps, and what a typo in a router does.

Run it from this day's folder:
    uv run demos/path_maps.py

The nodes and routers are first, under '# Section N' comments. The block
at the bottom runs each section in order, under the same comments.
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class DoorState(TypedDict, total=False):
    knock: str
    result: str


def listen(state: DoorState) -> dict:
    return {}


def open_door(state: DoorState) -> dict:
    return {'result': 'the door opens'}


def stay_shut(state: DoorState) -> dict:
    return {'result': 'the door stays shut'}


# Section 1: a router that returns a short LABEL instead of a node name.
def route_friend_or_stranger(state: DoorState) -> Literal['friend', 'stranger']:
    return 'friend' if state['knock'] == 'knock knock knock' else 'stranger'


# Section 2: a router with a typo ('open_dor'), and no Literal type hint.
def route_with_a_typo(state: DoorState):
    return 'open_dor'


# Section 3: the same typo, but this time with a Literal type hint.
def route_with_a_hint(state: DoorState) -> Literal['open_door', 'stay_shut']:
    return 'open_dor'


def build_graph(router, path_map=None) -> CompiledStateGraph:
    """The same door graph each time, with the router (and path map) you pass."""
    builder = StateGraph(DoorState)
    builder.add_node(listen)
    builder.add_node(open_door)
    builder.add_node(stay_shut)
    builder.add_edge(START, 'listen')
    builder.add_conditional_edges('listen', router, path_map)
    builder.add_edge('open_door', END)
    builder.add_edge('stay_shut', END)
    return builder.compile()


if __name__ == '__main__':
    # Section 1: the path map turns each label into a node name.
    graph = build_graph(route_friend_or_stranger, {'friend': 'open_door', 'stranger': 'stay_shut'})
    print('Section 1:', graph.invoke({'knock': 'knock knock knock'}))
    print('Section 1:', graph.invoke({'knock': 'BANG'}))

    # Section 2: no error! LangGraph prints a warning, and the graph just stops.
    graph = build_graph(route_with_a_typo)
    print('Section 2:', graph.invoke({'knock': 'knock knock knock'}))

    # Section 3: with the type hint, the typo is a KeyError you can't miss.
    graph = build_graph(route_with_a_hint)
    try:
        graph.invoke({'knock': 'knock knock knock'})
    except KeyError as error:
        print('Section 3: KeyError for', error)
