"""Day 4, exercise 1: fix the broken graph. (Reference solution)

The three bugs were:
1. `shout` returned a bare string instead of a dict.
2. `exclaim` wrote to 'mesage' (typo), which LangGraph silently drops.
3. The edge pointed at 'exclam' instead of 'exclaim'.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class MessageState(TypedDict):
    message: str


def shout(state: MessageState) -> dict:
    return {'message': state['message'].upper()}  # bug 1: was `return state['message'].upper()`


def exclaim(state: MessageState) -> dict:
    return {'message': state['message'] + '!!!'}  # bug 2: key was 'mesage'


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessageState)
    builder.add_node('shout', shout)
    builder.add_node('exclaim', exclaim)
    builder.add_edge(START, 'shout')
    builder.add_edge('shout', 'exclaim')  # bug 3: was 'exclam'
    builder.add_edge('exclaim', END)
    return builder.compile()


def main() -> None:
    print(build_graph().invoke({'message': 'hello'}))


if __name__ == '__main__':
    main()
