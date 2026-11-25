"""Day 2 demo: the five rules of how state flows.

Run it from this day's folder:
    uv run demos/state_rules.py

Each rule has its own section: the node it uses, then a show_rule_N()
function that runs it. Read each section, guess the output, THEN look at
what printed.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class PlayerState(TypedDict, total=False):
    name: str
    level: int
    items: list[str]
    mood: str


def run(*nodes, start: dict) -> dict:
    """Build a straight-line graph from the given node functions and run it."""
    builder = StateGraph(PlayerState)
    builder.add_sequence(list(nodes))
    builder.add_edge(START, nodes[0].__name__)
    builder.add_edge(nodes[-1].__name__, END)
    return builder.compile().invoke(start)


# Rule 1: a node returns only what it changes. Everything else is kept.
def level_up(state: PlayerState) -> dict:
    return {'level': state['level'] + 1}


def show_rule_1() -> None:
    print('Rule 1:', run(level_up, start={'name': 'Ada', 'level': 1}))
    # name is still there, even though level_up didn't return it.


# Rule 2: an update REPLACES the old value. It does not append.
def find_sword(state: PlayerState) -> dict:
    return {'items': ['sword']}


# If you want to add to a list, build the new list yourself from the old one.
def find_sword_properly(state: PlayerState) -> dict:
    return {'items': state['items'] + ['sword']}


def show_rule_2() -> None:
    print('Rule 2:', run(find_sword, start={'items': ['torch', 'rope']}))
    # The torch and rope are gone.
    print('Rule 2 (fixed):', run(find_sword_properly, start={'items': ['torch', 'rope']}))


# Rule 3: each node sees the latest state, including earlier nodes' changes.
def cheer_if_level_two(state: PlayerState) -> dict:
    return {'mood': 'happy' if state['level'] == 2 else 'meh'}


def show_rule_3() -> None:
    print('Rule 3:', run(level_up, cheer_if_level_two, start={'level': 1}))
    # cheer_if_level_two saw level 2, because level_up ran first.


# Rule 4: returning {} means 'no change'.
def do_nothing(state: PlayerState) -> dict:
    return {}


def show_rule_4() -> None:
    print('Rule 4:', run(do_nothing, start={'name': 'Ada', 'level': 5}))


# Rule 5: input can be partial, but reading a key nobody set is a KeyError.
def read_level(state: PlayerState) -> dict:
    return {'mood': f'level {state['level']}'}


def show_rule_5() -> None:
    try:
        run(read_level, start={'name': 'Ada'})
    except KeyError as exc:
        print('Rule 5: KeyError for', exc)
    # state.get('level', 1) is the fix when a key is genuinely optional.


def main() -> None:
    show_rule_1()
    show_rule_2()
    show_rule_3()
    show_rule_4()
    show_rule_5()


if __name__ == '__main__':
    main()
