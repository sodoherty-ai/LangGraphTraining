"""Exploring the map. Lanternfell v0.3 (week 3 capstone, reference solution).

Each function says which step it is and what to do. The README in
week03_branching_and_loops/day5_capstone/ explains every step in more detail.
This graph replaces last week's straight line. It reuses last week's
action nodes from adventure.py, and adds walking around the map:

    START -> read_action -> (route_action) -> buy | search | use_item | rest
                                              | not_understood | start_walk
    start_walk -> walk
    walk -> enter_room or end_turn                      (walk returns a Command)
    enter_room -> (route_after_room) -> walk | wander | escape | fall
    wander -> wander or enter_room                      (wander returns a Command)
    every action node, escape and fall -> end_turn -> END
"""

import operator
import random
from typing import Annotated, Literal

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from lanternfell.adventure import (
    Adventurer,
    TurnState,
    buy,
    end_turn,
    rest,
    search,
    use_item,
)

START_ROOM = 'gate'
EXIT_ROOM = 'tower'
MAZE_ROOM = 'maze'
RECURSION_LIMIT = 25
ESCAPED_LINE = 'You climb the Watchtower and see the way home. You escaped!'
LOST_LINE = 'You are lost in the maze, and stumble back to where you started.'
DIRECTIONS = {'n': 'north', 's': 'south', 'e': 'east', 'w': 'west'}
MAP = {
    'gate': {'name': 'the North Gate', 'exits': {'north': 'wood'}},
    'wood': {
        'name': 'the Whispering Wood',
        'exits': {'south': 'gate', 'east': 'ruins', 'north': 'maze'},
    },
    'ruins': {
        'name': 'the Old Ruins',
        'exits': {'west': 'wood', 'north': 'crypt'},
        'item': 'rusty key',
    },
    'crypt': {
        'name': 'the Crypt',
        'exits': {'south': 'ruins', 'east': 'tower'},
        'trap': 6,
        'locked': {'east': 'rusty key'},
    },
    'maze': {'name': 'the Hedge Maze', 'exits': {'south': 'wood'}},
    'tower': {'name': 'the Watchtower', 'exits': {}},
}


class Explorer(Adventurer):
    """Everything the game keeps between turns. This is the output schema."""

    room: str
    status: str  # 'exploring', 'escaped' or 'dead'
    found: list[str]  # rooms whose item has been picked up


class ExplorerInput(Explorer):
    """The input schema: the explorer so far, plus what the player typed."""

    action: str


class ExploreState(TurnState, total=False):
    """The overall state: last week's TurnState, plus these keys."""

    room: str
    status: str
    found: Annotated[list[str], operator.add]
    route: list[str]  # the directions still to walk this turn
    wander_steps: int  # how many steps taken in the maze this turn


def read_action(state: ExploreState) -> dict:
    """Done for you. Last week's read_action, without the unknown-verb line:
    not_understood() handles that now."""
    words = state['action'].lower().split()
    return {'verb': words[0] if words else '', 'target': ' '.join(words[1:])}


def not_understood(state: ExploreState) -> dict:
    """Done for you. The router sends any unknown verb here."""
    return {'log': ["You don't know how to do that. Try go, buy, search, use or rest."]}


def route_action(
    state: ExploreState,
) -> Literal['buy', 'search', 'use_item', 'rest', 'start_walk', 'not_understood']:
    """Step 1. The router after read_action. Return the name of the next node:

    verb 'buy'     -> 'buy'
    verb 'search'  -> 'search'
    verb 'use'     -> 'use_item'
    verb 'rest'    -> 'rest'
    verb 'go'      -> 'start_walk'
    anything else  -> 'not_understood'
    """
    verb = state['verb']
    if verb == 'go':
        return 'start_walk'

    if verb == 'use':
        return 'use_item'

    if verb in ('buy', 'search', 'rest'):
        return verb

    return 'not_understood'


def start_walk(state: ExploreState) -> dict:
    """Step 2. Turn the target into the route to walk.

    Split the target into words, and swap each short form in DIRECTIONS for
    its full name, so 'n east e' becomes ['north', 'east', 'east'].
    Return {'route': [...], 'wander_steps': 0}.
    If the route is empty, also log 'Go where? Try go north, or go n e.'
    """
    route = [DIRECTIONS.get(word, word) for word in state['target'].split()]
    update = {'route': route, 'wander_steps': 0}
    if not route:
        update['log'] = ['Go where? Try go north, or go n e.']

    return update


def walk(state: ExploreState) -> Command[Literal['enter_room', 'end_turn']]:
    """Step 3. Take the next step of the route. Returns a Command.

    If the route is empty, the walk is over: Command(goto='end_turn').
    Otherwise take the first direction off the route, and look at MAP[room]:

    No exit that way:
        log "You can't go <direction> from here.", clear the route, go to 'end_turn'
    The exit is in the room's 'locked' dict, and that item isn't in the inventory:
        log 'The way <direction> is locked. You need a <item>.',
        clear the route, go to 'end_turn'
    Otherwise:
        set room to the new room, keep the REST of the route,
        log 'You go <direction> to <new room name>.', go to 'enter_room'
    """
    route = state['route']
    if not route:
        return Command(goto='end_turn')

    direction = route[0]
    here = MAP[state['room']]
    if direction not in here['exits']:
        return Command(
            update={'route': [], 'log': [f"You can't go {direction} from here."]},
            goto='end_turn',
        )

    needed = here.get('locked', {}).get(direction)
    if needed and state['inventory'].get(needed, 0) < 1:
        return Command(
            update={
                'route': [],
                'log': [f'The way {direction} is locked. You need a {needed}.'],
            },
            goto='end_turn',
        )

    next_room = here['exits'][direction]
    return Command(
        update={
            'room': next_room,
            'route': route[1:],
            'log': [f'You go {direction} to {MAP[next_room]["name"]}.'],
        },
        goto='enter_room',
    )


def enter_room(state: ExploreState) -> dict:
    """Step 4. What happens when the hero arrives in a room.

    If the room has a 'trap', take that much hp away, and
        log 'A trap! You lose <trap> HP.'
    If the room has an 'item' and the room isn't in state['found'] yet,
        add one of the item to the inventory, add the room to found, and
        log 'You find a <item>.'
    Return only what changed (it can be {}).
    """
    room = MAP[state['room']]
    update = {'log': []}
    if 'trap' in room:
        update['hp'] = state['hp'] - room['trap']
        update['log'].append(f'A trap! You lose {room["trap"]} HP.')

    if 'item' in room and state['room'] not in state['found']:
        update['inventory'] = {room['item']: 1}
        update['found'] = [state['room']]
        update['log'].append(f'You find a {room["item"]}.')

    if not update['log']:
        return {}

    return update


def route_after_room(state: ExploreState) -> Literal['fall', 'escape', 'wander', 'walk']:
    """Step 5. The router after enter_room. Check in this order:

    hp is 0 or less             -> 'fall'
    the room is EXIT_ROOM       -> 'escape'
    the room is MAZE_ROOM       -> 'wander'
    otherwise                   -> 'walk' (carry on with the route)
    """
    if state['hp'] <= 0:
        return 'fall'

    if state['room'] == EXIT_ROOM:
        return 'escape'

    if state['room'] == MAZE_ROOM:
        return 'wander'

    return 'walk'


def wander(state: ExploreState) -> Command[Literal['wander', 'enter_room']]:
    """Step 6. One step lost in the maze. Returns a Command.

    Roll a ten-sided die with
        dice = random.Random(state['turn'] * 1000 + state['wander_steps'])
        dice.randint(1, 10)
    On a 1, the hero finds the way through: set room to EXIT_ROOM, clear
    the route, log 'You find a way through the maze!', and go to 'enter_room'.
    Otherwise add 1 to wander_steps and go to 'wander' again. (Log nothing.)
    """
    dice = random.Random(state['turn'] * 1000 + state['wander_steps'])
    if dice.randint(1, 10) == 1:
        return Command(
            update={
                'room': EXIT_ROOM,
                'route': [],
                'log': ['You find a way through the maze!'],
            },
            goto='enter_room',
        )

    return Command(update={'wander_steps': state['wander_steps'] + 1}, goto='wander')


def escape(state: ExploreState) -> dict:
    """Done for you."""
    return {'status': 'escaped', 'log': [ESCAPED_LINE]}


def fall(state: ExploreState) -> dict:
    """Done for you."""
    return {'status': 'dead', 'route': [], 'log': ['You fall, and your adventure ends here.']}


def build_graph() -> CompiledStateGraph:
    """Step 7. Wire the graph shown at the top of this file.

    Use ExploreState, with ExplorerInput and Explorer as the schemas.
    Add every node: read_action, buy, search, use_item, rest, not_understood,
    start_walk, walk, enter_room, wander, escape, fall and end_turn.
    Then add the edges:
      - START -> read_action
      - a conditional edge from read_action, using route_action
      - buy, search, use_item, rest, not_understood, escape and fall -> end_turn
      - start_walk -> walk
      - a conditional edge from enter_room, using route_after_room
      - end_turn -> END
    walk and wander need no edges: their Commands say where to go.
    """
    builder = StateGraph(ExploreState, input_schema=ExplorerInput, output_schema=Explorer)
    for node in [
        read_action,
        buy,
        search,
        use_item,
        rest,
        not_understood,
        start_walk,
        walk,
        enter_room,
        wander,
        escape,
        fall,
        end_turn,
    ]:
        builder.add_node(node)

    builder.add_edge(START, 'read_action')
    builder.add_conditional_edges('read_action', route_action)
    for node_name in ['buy', 'search', 'use_item', 'rest', 'not_understood', 'escape', 'fall']:
        builder.add_edge(node_name, 'end_turn')

    builder.add_edge('start_walk', 'walk')
    builder.add_conditional_edges('enter_room', route_after_room)
    builder.add_edge('end_turn', END)
    return builder.compile()


def start_exploring(adventurer: Adventurer) -> Explorer:
    """Step 8a. Add the three new keys to last week's adventurer:
    room START_ROOM, status 'exploring', and found [] (nothing found yet)."""
    return {**adventurer, 'room': START_ROOM, 'status': 'exploring', 'found': []}


def take_turn(explorer: Explorer, action: str) -> Explorer:
    """Step 8b. Run one turn, with a recursion limit of RECURSION_LIMIT.

    Invoke the graph with {**explorer, 'action': action} and the config
    {'recursion_limit': RECURSION_LIMIT}, and return the result.

    If it raises GraphRecursionError, the hero got lost in the maze. Return
    the explorer as it was before the turn, except:
        log  gets one more line, LOST_LINE
        turn goes up by 1
    """
    try:
        return build_graph().invoke(
            {**explorer, 'action': action}, {'recursion_limit': RECURSION_LIMIT}
        )
    except GraphRecursionError:
        return {
            **explorer,
            'log': explorer['log'] + [LOST_LINE],
            'turn': explorer['turn'] + 1,
        }
