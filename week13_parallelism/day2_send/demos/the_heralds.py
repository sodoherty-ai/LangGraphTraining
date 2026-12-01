"""Day 2 demo: the heralds.

Run it from this day's folder:
    uv run demos/the_heralds.py

The mayor of Grafholt has news, and sends a herald to every village on
today's list. How many villages there are is only known when the graph
runs, so the heralds are sent with Send. Each ride takes a second. No
model is needed. The numbered comments match the lesson.
"""

import operator
import time
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

RIDE_SECONDS = 1


class NewsState(TypedDict):
    news: str
    villages: list[str]
    replies: Annotated[list[str], operator.add]
    summary: str


# 2. What one herald is given: only what that herald needs.
class Errand(TypedDict):
    news: str
    village: str


def announce(state: NewsState) -> dict:
    return {'news': 'The harvest fair opens on Saturday.'}


# 1. A router that returns a Send for each village.
def route_heralds(state: NewsState) -> list[Send] | Literal['gather']:
    # 4. No villages, no heralds: go straight to gather.
    if not state['villages']:
        return 'gather'

    return [
        Send('herald', {'news': state['news'], 'village': village}) for village in state['villages']
    ]


# 2. The herald reads its Errand, not the whole state.
def herald(errand: Errand) -> dict:
    time.sleep(RIDE_SECONDS)
    return {'replies': [f'{errand["village"]} heard: {errand["news"]}']}


def gather(state: NewsState) -> dict:
    if not state['replies']:
        return {'summary': 'No heralds rode out today.'}

    return {'summary': f'{len(state["replies"])} villages have heard the news.'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(NewsState)
    builder.add_node('announce', announce)
    builder.add_node('herald', herald)
    builder.add_node('gather', gather)
    builder.add_edge(START, 'announce')

    # 3. The list says where the router can go: Send to herald, or gather.
    builder.add_conditional_edges('announce', route_heralds, ['herald', 'gather'])
    builder.add_edge('herald', 'gather')
    builder.add_edge('gather', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()

    # 1. Four villages today.
    villages = ['Ashford', 'Millbrook', 'Stonebridge', 'Wychwood']
    started = time.monotonic()
    result = graph.invoke({'villages': villages, 'replies': []})
    for reply in result['replies']:
        print(f'  {reply}')

    print(result['summary'])
    print(f'That took {time.monotonic() - started:.1f} seconds, for {len(villages)} rides.')

    # 4. No villages at all.
    result = graph.invoke({'villages': [], 'replies': []})
    print(f'\nWith no villages: {result["summary"]}')


if __name__ == '__main__':
    main()
