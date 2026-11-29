"""Day 1 demo: conditional edges.

Run it from this day's folder:
    uv run demos/weather.py

It also saves a drawing of the graph to demos/weather_graph.md.

Before a trip, the graph checks the weather and packs for it. Which node
runs after check_weather depends on the state. The numbered comments
match the lesson.
"""

from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TripState(TypedDict, total=False):
    weather: str
    packed: str


def check_weather(state: TripState) -> dict:
    return {'weather': state['weather'].strip().lower()}


def pack_umbrella(state: TripState) -> dict:
    return {'packed': 'an umbrella'}


def pack_sunhat(state: TripState) -> dict:
    return {'packed': 'a sunhat'}


def pack_a_book(state: TripState) -> dict:
    return {'packed': 'a book, and you stay at home'}


# 1. A ROUTING FUNCTION. It reads the state and returns the NAME of the
#    node to run next. It doesn't change the state. Router names start
#    with route_ so you can spot them.
def route_by_weather(state: TripState) -> Literal['pack_umbrella', 'pack_sunhat', 'pack_a_book']:
    if state['weather'] == 'rain':
        return 'pack_umbrella'

    if state['weather'] == 'sun':
        return 'pack_sunhat'

    return 'pack_a_book'


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(TripState)
    builder.add_node(check_weather)
    builder.add_node(pack_umbrella)
    builder.add_node(pack_sunhat)
    builder.add_node(pack_a_book)
    builder.add_edge(START, 'check_weather')

    # 2. A CONDITIONAL EDGE. After check_weather, call route_by_weather and go
    #    wherever it says.
    builder.add_conditional_edges('check_weather', route_by_weather)

    # 3. Every branch still needs a way to END.
    builder.add_edge('pack_umbrella', END)
    builder.add_edge('pack_sunhat', END)
    builder.add_edge('pack_a_book', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()

    # 4. Same graph, three different paths.
    for weather in ['Rain', 'sun', 'snow']:
        print(f'{weather}:', graph.invoke({'weather': weather}))

    # 5. The drawing shows every path the graph COULD take, as dotted lines.
    #    It's saved next to this file, as in week 1, so you can preview it.
    mermaid = graph.get_graph().draw_mermaid()
    out = Path(__file__).with_name('weather_graph.md')
    out.write_text(f'# Packing for the weather\n\n```mermaid\n{mermaid}```\n')
    print(f'\nSaved the drawing to {out.name}')
