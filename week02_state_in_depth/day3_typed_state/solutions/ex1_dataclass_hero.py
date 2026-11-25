"""Day 3, exercise 1: a dataclass hero. (Reference solution)

A training graph whose state is a dataclass. Give the fields defaults so
a caller only has to pass a name, then write the node.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from dataclasses import dataclass, field

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


@dataclass
class HeroState:
    """Give level, hp and items defaults of 1, 10 and an empty list.
    Leave name without a default, so it must always be passed in.

    A list default needs field(default_factory=list), not = []. Try = []
    first if you're curious: Python refuses, and the error tells you why.
    """

    name: str
    level: int = 1
    hp: int = 10
    items: list[str] = field(default_factory=list)


def train(state: HeroState) -> dict:
    """Go up one level, gain 5 hp, and add 'training sword' to the items.

    The state is a dataclass, so read it with state.level, not state['level'].
    Return the new values as a dict, the same as always. items has no
    reducer, so build the new list: state.items + ['training sword'].

    build_graph().invoke({'name': 'Ada'}) ends with
        {'name': 'Ada', 'level': 2, 'hp': 15, 'items': ['training sword']}
    """
    return {
        'level': state.level + 1,
        'hp': state.hp + 5,
        'items': state.items + ['training sword'],
    }


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(HeroState)
    builder.add_node(train)
    builder.add_edge(START, 'train')
    builder.add_edge('train', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'name': 'Ada'}))
