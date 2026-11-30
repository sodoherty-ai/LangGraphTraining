"""Week 5 capstone: the game master. (Reference solution)

The player types anything. The game master, a model with tools, decides
which actions to take. Each tool plays one action with last week's
explore.py, so the rules stay in your code:

    START -> game_master -> (tools_condition) -> tools or END
    tools -> game_master

Check your work, from week05_tools_and_agents/day5_capstone:
    uv run pytest
"""

from dataclasses import dataclass

from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Command, RetryPolicy

from lanternfell.adventure import SHOP
from lanternfell.explore import MAP, Explorer
from lanternfell.explore import take_turn as explore_turn

GAME_MASTER_PROMPT = (
    'You are the game master of Lanternfell, a misty fantasy text adventure. '
    'The player says what they want to do, and you use your tools to do it. '
    'Use look to see where the hero is and what they carry. '
    'Use go, search, buy, use and rest to act, one tool call at a time. '
    'Only the tools decide what happens: never invent exits, items or results. '
    "If the player asks for something the tools can't do, say so. "
    'When you have finished, tell the player what happened in two or three vivid '
    'sentences, in the second person.'
)
RECURSION_LIMIT = 12
LOST_THREAD = 'The game master loses the thread. Try again, one thing at a time.'
ACTIONS = ['go', 'search', 'buy', 'use', 'rest']


class GameState(MessagesState):
    explorer: Explorer  # the game so far, from week 3


@dataclass
class Context:
    model: BaseChatModel


# ---------- Step 1: look ----------


@tool
def look(runtime: ToolRuntime[Context, GameState]) -> str:
    """Look around: where the hero is, the ways out, their HP, gold and
    bag, and what the shop sells."""
    explorer = runtime.state['explorer']
    room = MAP[explorer['room']]
    ways = ', '.join(room['exits']) or 'none'
    bag = ', '.join(f'{item} x{count}' for item, count in explorer['inventory'].items())
    shop = ', '.join(f'{item} ({price} gold)' for item, price in SHOP.items())
    return (
        f'The hero is at {room["name"]}. Ways out: {ways}.\n'
        f'HP {explorer["hp"]}, gold {explorer["gold"]}. Bag: {bag or "empty"}.\n'
        f'The shop sells: {shop}.'
    )


# ---------- Step 2: the action tools ----------


def play(command: str, runtime: ToolRuntime[Context, GameState]) -> Command | str:
    """Done for you. Play one command, like 'go north east', with last
    week's explore.py, and return a Command that saves the explorer and
    sends the new log lines back to the model."""
    explorer = runtime.state['explorer']
    if explorer['status'] != 'exploring':
        return 'The adventure is over. Nothing more can happen.'

    # ToolNode runs a reply's tool calls side by side, all starting from the
    # same state. Two actions at once would each miss the other's changes,
    # so only the first action in a reply is played.
    calls = runtime.state['messages'][-1].tool_calls
    first_action = next(call for call in calls if call['name'] in ACTIONS)
    if first_action['id'] != runtime.tool_call_id:
        return 'Not played: one action at a time. Try this again now.'

    after = explore_turn(explorer, command)
    events = '\n'.join(after['log'][len(explorer['log']) :])
    return Command(
        update={
            'explorer': after,
            'messages': [ToolMessage(events, tool_call_id=runtime.tool_call_id)],
        }
    )


@tool
def go(directions: str, runtime: ToolRuntime[Context, GameState]) -> Command | str:
    """Walk the hero along a route. directions is one or more of north,
    south, east and west, separated by spaces, like 'north east'."""
    return play(f'go {directions}', runtime)


@tool
def search(runtime: ToolRuntime[Context, GameState]) -> Command | str:
    """Search the room the hero is in."""
    return play('search', runtime)


@tool
def buy(item: str, runtime: ToolRuntime[Context, GameState]) -> Command | str:
    """Buy one item from the shop. item is its name, like torch."""
    return play(f'buy {item}', runtime)


@tool
def use(item: str, runtime: ToolRuntime[Context, GameState]) -> Command | str:
    """Use one item from the hero's bag. item is its name, like potion."""
    return play(f'use {item}', runtime)


@tool
def rest(runtime: ToolRuntime[Context, GameState]) -> Command | str:
    """Rest for a while, to get back a little HP."""
    return play('rest', runtime)


TOOLS = [look, go, search, buy, use, rest]


# ---------- Step 3: game_master ----------


def game_master(state: GameState, runtime: Runtime[Context]) -> dict:
    """Bind TOOLS to the model, and invoke it with
    SystemMessage(GAME_MASTER_PROMPT) in front of state['messages'].
    Return the reply in the messages key."""
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(GAME_MASTER_PROMPT)] + state['messages'])
    return {'messages': [reply]}


# ---------- Step 4: build_graph ----------


def build_graph() -> CompiledStateGraph:
    """The agent loop, with context_schema=Context:

        START -> game_master
        game_master -> (tools_condition) -> tools or END
        tools -> game_master

    The tools node is ToolNode(TOOLS). Give game_master a
    RetryPolicy(max_attempts=3, initial_interval=0.1).
    """
    builder = StateGraph(GameState, context_schema=Context)
    builder.add_node(game_master, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1))
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'game_master')
    builder.add_conditional_edges('game_master', tools_condition)
    builder.add_edge('tools', 'game_master')
    return builder.compile()


def show_step(message: BaseMessage) -> None:
    """Done for you. Print one step of the game master's turn as it happens:
    each action it tries, and what the game says back. Looking around is
    shown, but its answer isn't, because the status line already says it."""
    if message.type == 'ai':
        for call in message.tool_calls:
            details = ' '.join(str(value) for value in call['args'].values())
            print(f'  > {call["name"]} {details}'.rstrip())
    elif message.type == 'tool' and message.name != 'look':
        for line in message.text.splitlines():
            print(f'    {line}')


def take_turn(
    explorer: Explorer, text: str, model: BaseChatModel, show_steps: bool = False
) -> tuple[Explorer, str]:
    """Done for you. Play one turn. Returns the explorer after the turn,
    and what the game master says.

    Each turn starts a new conversation with just what the player typed,
    so the messages (and the cost) don't pile up. If the game master goes
    round the loop too many times, nothing changes this turn.

    With show_steps=True, each action is printed as soon as it's played,
    using stream(stream_mode='values') as on day 2."""
    start = {'explorer': explorer, 'messages': [HumanMessage(text)]}
    config = {'recursion_limit': RECURSION_LIMIT}
    result = start
    shown = 1
    try:
        for result in build_graph().stream(
            start, config, context=Context(model=model), stream_mode='values'
        ):
            if show_steps:
                for message in result['messages'][shown:]:
                    show_step(message)

            shown = len(result['messages'])
    except GraphRecursionError:
        return explorer, LOST_THREAD

    return result['explorer'], result['messages'][-1].text
