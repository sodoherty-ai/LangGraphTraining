"""One turn of the adventure. Lanternfell v0.2 (week 2 capstone, reference solution).

Each function says which step it is and what to do. The README in
week02_state_in_depth/day5_capstone/ explains every step in more detail.
Each call to take_turn() runs this graph once, for one thing the player typed:

    START -> read_action -> buy -> search -> use_item -> rest -> end_turn -> END

Every action node checks the verb first, and returns {} if the action
isn't for it. Next week, conditional edges let the graph skip those
nodes instead.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

VERBS = ['buy', 'search', 'use', 'rest']
SHOP = {'torch': 5, 'rope': 8, 'potion': 12}
FINDS = ['gold', 'potion', 'nothing', 'rope', 'gold', 'rusty key']
POTION_HP = 10
REST_HP = 2
STARTING_KIT = {
    'warrior': {'sword': 1, 'potion': 1},
    'mage': {'staff': 1, 'potion': 2},
    'rogue': {'dagger': 1, 'rope': 1},
}


def merge_counts(current: dict[str, int], update: dict[str, int]) -> dict[str, int]:
    """Step 1. The inventory's reducer.

    Return a NEW dict: the counts in `current`, with each count in `update`
    added on. A negative count takes items away. Leave out any item whose
    count ends up at 0 or less.

        merge_counts({'potion': 2, 'rope': 1}, {'potion': -1, 'torch': 1})
            -> {'potion': 1, 'rope': 1, 'torch': 1}

    Don't change `current` or `update`.
    """
    counts = dict(current)
    for item, change in update.items():
        counts[item] = counts.get(item, 0) + change

    return {item: count for item, count in counts.items() if count > 0}


class Adventurer(TypedDict):
    """Everything the game keeps between turns. This is the output schema."""

    hp: int
    gold: int
    inventory: dict[str, int]
    log: list[str]
    turn: int


class TurnInput(Adventurer):
    """The input schema: the adventurer so far, plus what the player typed."""

    action: str


class TurnState(TypedDict, total=False):
    """Step 2. The overall state. Give these keys reducers:

    gold       operator.add   nodes return the gold gained or spent
    inventory  merge_counts   nodes return the change in each item's count
    log        operator.add   nodes return only their new lines
    turn       operator.add   end_turn returns 1

    hp, action, verb and target stay as they are.
    """

    action: str
    verb: str
    target: str
    hp: int
    gold: Annotated[int, operator.add]
    inventory: Annotated[dict[str, int], merge_counts]
    log: Annotated[list[str], operator.add]
    turn: Annotated[int, operator.add]


def read_action(state: TurnState) -> dict:
    """Step 3. Split the action into a verb and a target.

    Lowercase the action and split it into words. The first word is the
    verb, and the rest, joined with single spaces, is the target.

        'Buy  Potion'  ->  verb 'buy', target 'potion'
        'search'       ->  verb 'search', target ''
        ''             ->  verb '', target ''

    If the verb isn't in VERBS, also add this line to the log:
        "You don't know how to do that. Try buy, search, use or rest."

    Return {'verb': ..., 'target': ...}, plus 'log' when needed.
    """
    words = state['action'].lower().split()
    verb = words[0] if words else ''
    update = {'verb': verb, 'target': ' '.join(words[1:])}
    if verb not in VERBS:
        update['log'] = ["You don't know how to do that. Try buy, search, use or rest."]

    return update


def buy(state: TurnState) -> dict:
    """Step 4. Buy one of the target from the SHOP.

    If the verb isn't 'buy', return {}.
    If the shop doesn't sell it:  log 'The shop has no <target>.'
    If there isn't enough gold:   log 'You need <price> gold for a <target>.'
    Otherwise spend the gold, add one to the inventory, and
                                  log 'You buy a <target> for <price> gold.'

    With the reducers, a purchase returns only the CHANGES:
        {'gold': -price, 'inventory': {target: 1}, 'log': [...]}
    """
    if state['verb'] != 'buy':
        return {}

    target = state['target']
    if target not in SHOP:
        return {'log': [f'The shop has no {target}.']}

    price = SHOP[target]
    if state['gold'] < price:
        return {'log': [f'You need {price} gold for a {target}.']}

    return {
        'gold': -price,
        'inventory': {target: 1},
        'log': [f'You buy a {target} for {price} gold.'],
    }


def search(state: TurnState) -> dict:
    """Step 5. Search the area.

    If the verb isn't 'search', return {}.
    What you find is FINDS[state['turn'] % len(FINDS)], so it changes each turn.

    'gold'     add 10 gold, and log 'You find 10 gold.'
    'nothing'  log 'You find nothing.'
    anything else is an item: add one to the inventory, and
               log 'You find a <item>.'
    """
    if state['verb'] != 'search':
        return {}

    found = FINDS[state['turn'] % len(FINDS)]
    if found == 'gold':
        return {'gold': 10, 'log': ['You find 10 gold.']}

    if found == 'nothing':
        return {'log': ['You find nothing.']}

    return {'inventory': {found: 1}, 'log': [f'You find a {found}.']}


def use_item(state: TurnState) -> dict:
    """Step 6. Use an item from the inventory.

    If the verb isn't 'use', return {}.
    If the hero has none of the target:  log 'You have no <target>.'
    A potion is used up, adds POTION_HP to hp, and
        logs 'You drink a potion. (+10 HP)'
    Anything else stays in the bag, and
        logs 'You wave the <target> around. Nothing happens.'

    hp has no reducer, so return the NEW hp: state['hp'] + POTION_HP.
    """
    if state['verb'] != 'use':
        return {}

    target = state['target']
    if state['inventory'].get(target, 0) < 1:
        return {'log': [f'You have no {target}.']}

    if target == 'potion':
        return {
            'hp': state['hp'] + POTION_HP,
            'inventory': {'potion': -1},
            'log': [f'You drink a potion. (+{POTION_HP} HP)'],
        }

    return {'log': [f'You wave the {target} around. Nothing happens.']}


def rest(state: TurnState) -> dict:
    """Done for you, as an example of an action node."""
    if state['verb'] != 'rest':
        return {}

    return {'hp': state['hp'] + REST_HP, 'log': [f'You rest for a while. (+{REST_HP} HP)']}


def end_turn(state: TurnState) -> dict:
    """Done for you. Every turn counts, even one where nothing happened."""
    return {'turn': 1}


def build_graph() -> CompiledStateGraph:
    """Step 7. Wire the six nodes in the order shown at the top of this file.

    Use TurnState as the overall state, TurnInput as the input schema and
    Adventurer as the output schema. Return the COMPILED graph.
    """
    builder = StateGraph(TurnState, input_schema=TurnInput, output_schema=Adventurer)
    builder.add_sequence([read_action, buy, search, use_item, rest, end_turn])
    builder.add_edge(START, 'read_action')
    builder.add_edge('end_turn', END)
    return builder.compile()


def start_adventure(hero: dict) -> Adventurer:
    """Step 8a. Turn a hero from week 1's create_hero() into an Adventurer.

    hp and gold come from the hero. The inventory is a COPY of the
    STARTING_KIT for the hero's class. The log starts with one line,
    '<name> <title> sets out from Lanternfell.', and turn starts at 0.
    """
    return {
        'hp': hero['hp'],
        'gold': hero['gold'],
        'inventory': dict(STARTING_KIT[hero['hero_class']]),
        'log': [f'{hero['name']} {hero['title']} sets out from Lanternfell.'],
        'turn': 0,
    }


def take_turn(adventurer: Adventurer, action: str) -> Adventurer:
    """Step 8b. Run one turn and return the adventurer afterwards.

    Invoke the graph with everything in `adventurer`, plus 'action'.
    {**adventurer, 'action': action} builds that dict.
    """
    return build_graph().invoke({**adventurer, 'action': action})
