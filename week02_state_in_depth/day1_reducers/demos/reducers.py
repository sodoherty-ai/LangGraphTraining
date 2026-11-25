"""Day 1 demo: reducers.

Run it from this day's folder:
    uv run demos/reducers.py

The two states and the nodes are first, each under a '# Section N'
comment. The block at the bottom runs each section in order, under the
same comments. Guess each output before you run the file.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Overwrite


# Section 1: a plain key. An update replaces the old value (week 1, rule 2).
class PlainBag(TypedDict, total=False):
    items: list[str]


# Section 2: the same key with a reducer. Annotated[list[str], operator.add]
# means 'this is a list of strings, and updates are combined with +'.
class Bag(TypedDict, total=False):
    items: Annotated[list[str], operator.add]
    gold: Annotated[int, operator.add]


def run(label: str, state_class: type, *nodes, start: dict) -> None:
    """Build a NEW straight-line graph from the given nodes, run it, and
    print the result after the label. The same helper as week 1's
    state_rules.py, except you also pass the state class to use."""
    builder = StateGraph(state_class)
    builder.add_sequence(list(nodes))
    builder.add_edge(START, nodes[0].__name__)
    builder.add_edge(nodes[-1].__name__, END)
    result = builder.compile().invoke(start)
    print(f'{label}:', result)


# Sections 1 and 2: each node finds one item and returns only that item.
def find_sword(state: dict) -> dict:
    return {'items': ['sword']}


def find_shield(state: dict) -> dict:
    return {'items': ['shield']}


# Section 4: a reducer works on numbers too. The node returns the CHANGE.
def pay_for_sword(state: Bag) -> dict:
    return {'gold': -5}


# Section 5: the doubling trap. Building the new list yourself, like in
# week 1, is wrong when the key has a reducer.
def find_sword_the_old_way(state: Bag) -> dict:
    return {'items': state['items'] + ['sword']}


# Section 6: Overwrite skips the reducer and replaces the value.
def drop_everything(state: Bag) -> dict:
    return {'items': Overwrite(['lucky coin'])}


if __name__ == '__main__':
    # Section 1: no reducer, so the torch and rope are replaced.
    run('Section 1', PlainBag, find_sword, start={'items': ['torch', 'rope']})

    # Section 2: the same node with a reducer. Now the sword is added.
    run('Section 2', Bag, find_sword, find_shield, start={'items': ['torch', 'rope']})

    # Section 3: reducer keys start empty ([] and 0), even if you pass nothing.
    run('Section 3', Bag, find_sword, start={})

    # Section 4: 20 gold, minus 5 for the sword.
    run('Section 4', Bag, find_sword, pay_for_sword, start={'items': [], 'gold': 20})

    # Section 5: the old items come back twice.
    run('Section 5', Bag, find_sword_the_old_way, start={'items': ['torch', 'rope']})

    # Section 6: Overwrite replaces the bag, reducer or not.
    run('Section 6', Bag, drop_everything, start={'items': ['torch', 'rope']})
