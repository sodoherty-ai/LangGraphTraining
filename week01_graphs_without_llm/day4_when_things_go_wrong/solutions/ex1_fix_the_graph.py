"""Day 4, exercise 1: fix the broken graph. (Reference solution)

This graph should turn {'message': 'hello'} into {'message': 'HELLO!!!'}.
It has three bugs, each one a mistake from the gotchas demo: one fails at
compile time, one at run time, and one fails silently. Fix all three
without restructuring the graph. Each fix is a small edit.

Check your work, from this day's folder:
    uv run exercises/ex1_fix_the_graph.py
    uv run pytest -k ex1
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
