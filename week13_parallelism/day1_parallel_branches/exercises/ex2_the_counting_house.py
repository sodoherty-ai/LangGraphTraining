"""Day 1, exercise 2: the counting house.

Three clerks count the guild's three chests of gold at the same time.
Each writes its chest's count, and adds it to the total. The graph is
done for you, but the reducers someone wrote lose gold. Fix them.

    START -> red_chest, blue_chest, iron_chest (at the same time) -> tally -> END

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it:
    uv run exercises/ex2_the_counting_house.py
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


def keep_newest(old: dict[str, int], new: dict[str, int]) -> dict[str, int]:
    """Keeps only the newest write."""
    return new


def keep_bigger(old: int, new: int) -> int:
    """Keeps the bigger number."""
    return max(old, new)


def merge_counts(old: dict[str, int], new: dict[str, int]) -> dict[str, int]:
    """A reducer for counts. Return one dict holding the keys of both old
    and new. Where both have a key, new's number wins. Hint: old | new.

    Each clerk writes a different key, so it doesn't matter which clerk's
    write comes first."""
    # TODO
    raise NotImplementedError


class CountingState(TypedDict):
    # Each clerk writes {'their chest': gold}. The reducer was keep_newest,
    # which keeps only the last write. Change it to merge_counts.
    counts: Annotated[dict[str, int], keep_newest]

    # Each clerk writes the gold in their chest. The reducer was keep_bigger, which
    # keeps the bigger number. Change it to one that adds them: operator.add.
    total: Annotated[int, keep_bigger]
    summary: str


def red_chest(state: CountingState) -> dict:
    return {'counts': {'red chest': 120}, 'total': 120}


def blue_chest(state: CountingState) -> dict:
    return {'counts': {'blue chest': 75}, 'total': 75}


def iron_chest(state: CountingState) -> dict:
    return {'counts': {'iron chest': 300}, 'total': 300}


def tally(state: CountingState) -> dict:
    lines = [f'  {chest}: {gold}' for chest, gold in sorted(state['counts'].items())]
    lines.append(f'  total: {state["total"]}')
    return {'summary': '\n'.join(lines)}


def build_graph() -> CompiledStateGraph:
    """Done for you."""
    builder = StateGraph(CountingState)
    builder.add_node('red_chest', red_chest)
    builder.add_node('blue_chest', blue_chest)
    builder.add_node('iron_chest', iron_chest)
    builder.add_node('tally', tally)
    builder.add_edge(START, 'red_chest')
    builder.add_edge(START, 'blue_chest')
    builder.add_edge(START, 'iron_chest')
    builder.add_edge('red_chest', 'tally')
    builder.add_edge('blue_chest', 'tally')
    builder.add_edge('iron_chest', 'tally')
    builder.add_edge('tally', END)
    return builder.compile()


def main() -> None:
    result = build_graph().invoke({'counts': {}, 'total': 0})
    print('The counting house:')
    print(result['summary'])


if __name__ == '__main__':
    main()
