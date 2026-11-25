"""Day 4 demo: drawing a graph.

Run it from this day's folder:
    uv run demos/draw_graph.py

It prints a Mermaid diagram and saves it to demos/tea_graph.md.
Open that file in PyCharm or VS Code and switch to the preview to see
the picture, or paste the printed text into https://mermaid.live
"""

from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TeaState(TypedDict, total=False):
    steps: list[str]


def boil_water(state: TeaState) -> dict:
    return {'steps': state.get('steps', []) + ['boiled']}


def brew(state: TeaState) -> dict:
    return {'steps': state['steps'] + ['brewed']}


def pour(state: TeaState) -> dict:
    return {'steps': state['steps'] + ['poured']}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(TeaState)
    builder.add_sequence([boil_water, brew, pour])
    builder.add_edge(START, 'boil_water')
    builder.add_edge('pour', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()

    # The drawing happens here.
    mermaid = graph.get_graph().draw_mermaid()
    print(mermaid)

    out = Path(__file__).with_name('tea_graph.md')
    out.write_text(f'# Making tea\n\n```mermaid\n{mermaid}```\n')
    print(f'Saved the diagram to {out}')

    # Two other options. Both need extras, so they're left as comments.
    #
    # 1. ASCII art in the terminal (needs: uv add --dev grandalf)
    #    print(graph.get_graph().draw_ascii())
    #
    # 2. A PNG image. This sends the diagram to the mermaid.ink web service:
    #    Path('graph.png').write_bytes(graph.get_graph().draw_mermaid_png())


if __name__ == '__main__':
    main()
