"""Day 3 demo: Command.

Run it from this day's folder:
    uv run demos/toll_bridge.py

A troll guards a bridge, and the toll is 3 coins. The troll takes the
coins AND decides where you go next, in one return. The numbered
comments match the lesson.
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

TOLL = 3


class BridgeState(TypedDict, total=False):
    coins: int
    message: str


# 1. The node returns a Command instead of a dict. 'update' is the state
#    change, exactly what a dict would hold. 'goto' is the next node.
# 2. The return type lists where it can go, like a router's Literal.
def troll(state: BridgeState) -> Command[Literal['cross', 'turn_back']]:
    if state['coins'] >= TOLL:
        return Command(
            update={'coins': state['coins'] - TOLL, 'message': 'The troll takes 3 coins.'},
            goto='cross',
        )

    return Command(update={'message': 'The troll laughs at your empty purse.'}, goto='turn_back')


def cross(state: BridgeState) -> dict:
    return {'message': state['message'] + ' You cross the bridge.'}


def turn_back(state: BridgeState) -> dict:
    return {'message': state['message'] + ' You turn back.'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(BridgeState)
    builder.add_node(troll)
    builder.add_node(cross)
    builder.add_node(turn_back)
    builder.add_edge(START, 'troll')

    # 3. No edges out of troll. Its Command says where to go.
    builder.add_edge('cross', END)
    builder.add_edge('turn_back', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()

    # 4. Two purses, two paths.
    print(graph.invoke({'coins': 5}))
    print(graph.invoke({'coins': 1}))

    # 5. The drawing still shows both paths out of troll, thanks to the
    #    return type in point 2.
    print()
    for edge in graph.get_graph().edges:
        print(edge.source, '->', edge.target)
