"""Day 2 demo: the five rules of how state flows.

Run it from this day's folder:
    uv run demos/state_rules.py

The nodes for each rule are first, under a '# Rule N' comment. main() at
the bottom runs them in order, under the same comments. Read each rule,
guess the output, THEN look at what printed.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class PlayerState(TypedDict, total=False):
    name: str
    level: int
    items: list[str]
    mood: str


def run(label: str, *nodes, start: dict) -> None:
    """Build a NEW straight-line graph from the given nodes, run it, and
    print the result after the label.

    The nodes run in the order given: START -> first -> ... -> last -> END.
    Each call is a separate graph that starts from `start`, so nothing
    carries over from one call to the next.
    """
    builder = StateGraph(PlayerState)
    builder.add_sequence(list(nodes))
    builder.add_edge(START, nodes[0].__name__)
    builder.add_edge(nodes[-1].__name__, END)
    result = builder.compile().invoke(start)
    print(f'{label}:', result)


# Rule 1: a node returns only what it changes. Everything else is kept.
def level_up(state: PlayerState) -> dict:
    return {'level': state['level'] + 1}


# Rule 2: an update REPLACES the old value. It does not append.
def find_sword(state: PlayerState) -> dict:
    return {'items': ['sword']}


# If you want to add to a list, build the new list yourself from the old one.
def find_sword_properly(state: PlayerState) -> dict:
    return {'items': state['items'] + ['sword']}


# Rule 3: each node sees the latest state, including earlier nodes' changes.
def cheer_if_level_two(state: PlayerState) -> dict:
    return {'mood': 'happy' if state['level'] == 2 else 'meh'}


# Rule 4: returning {} means 'no change'. So does returning None.
def do_nothing(state: PlayerState) -> dict:
    return {}


def return_none(state: PlayerState) -> None:
    return None


# But a key set to None IS a change: the value becomes None.
def clear_level(state: PlayerState) -> dict:
    return {'level': None}


# Rule 5: input can be partial, but reading a key nobody set is a KeyError.
def read_level(state: PlayerState) -> dict:
    return {'mood': f'level {state['level']}'}


def main() -> None:
    # Rule 1: name is still there, even though level_up didn't return it.
    run('Rule 1', level_up, start={'name': 'Ada', 'level': 1})

    # Rule 2: the torch and rope are gone. The fixed version keeps them.
    run('Rule 2', find_sword, start={'items': ['torch', 'rope']})
    run('Rule 2 (fixed)', find_sword_properly, start={'items': ['torch', 'rope']})

    # Rule 3: ONE graph with two nodes: level_up, then cheer_if_level_two.
    # cheer_if_level_two sees level 2, because level_up ran first.
    run('Rule 3', level_up, cheer_if_level_two, start={'level': 1})

    # Rule 4: {} and None change nothing. {'level': None} sets level to None.
    run('Rule 4', do_nothing, start={'name': 'Ada', 'level': 5})
    run('Rule 4 (None)', return_none, start={'name': 'Ada', 'level': 5})
    run('Rule 4 (key set to None)', clear_level, start={'name': 'Ada', 'level': 5})

    # Rule 5: nobody set level. state.get('level', 1) is the fix when a key
    # is genuinely optional.
    try:
        run('Rule 5', read_level, start={'name': 'Ada'})
    except KeyError as exc:
        print('Rule 5: KeyError for', exc)


if __name__ == '__main__':
    main()
