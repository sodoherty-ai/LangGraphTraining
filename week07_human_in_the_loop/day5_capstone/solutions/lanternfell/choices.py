"""Week 7 capstone: the game asks you. (Reference solution)

The game master can stop in the middle of a turn and ask the player:
a real choice when the story needs one, and a yes or no before walking
into a trap. The question is saved like everything else, so it's still
waiting if you quit and come back.

The turn graph is week 6's, with the game master's new tools inside:

    START -> play_turn -> END

Check your work, from week07_human_in_the_loop/day5_capstone:
    uv run pytest
"""

from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Command, RetryPolicy, interrupt

from lanternfell import game_master
from lanternfell.explore import DIRECTIONS, MAP, Explorer
from lanternfell.explore import take_turn as explore_turn
from lanternfell.game_master import ACTIONS, GameState
from lanternfell.saves import Context, SaveState, slot_config

YES_OR_NO = ['yes', 'no']
MAX_ATTEMPTS = 3
NO_ANSWER = 'The player gave no clear answer. Do not choose for them.'
STAYED_PUT = 'The player decided not to risk it. The hero stays where they are.'
ONE_AT_A_TIME = 'Not done: one thing at a time. Try this again now.'
CHOICES_PROMPT = game_master.GAME_MASTER_PROMPT + (
    ' When the player faces a real choice, like which way to try or whether to '
    'risk something, use ask_player with two to four short choices, then act on '
    'the answer. Never ask about something the player has already told you.'
)

# The runtime the game master's tools get, as in week 5.
GameRuntime = ToolRuntime[game_master.Context, GameState]


def may_ask(runtime: GameRuntime) -> bool:
    """Done for you. True if this tool call is the first one in the model's
    reply that acts or asks. Only that one may ask the player, so the game
    never waits on two questions at once."""
    calls = runtime.state['messages'][-1].tool_calls
    first = next(call for call in calls if call['name'] in [*ACTIONS, 'ask_player'])
    return first['id'] == runtime.tool_call_id


def trapped_rooms(explorer: Explorer, directions: str) -> list[str]:
    """Done for you. The rooms with a trap along a route, like 'north east',
    in the order the hero would walk into them."""
    room, trapped = explorer['room'], []
    for word in directions.split():
        room = MAP[room]['exits'].get(DIRECTIONS.get(word, word))
        if room is None:
            break

        if 'trap' in MAP[room]:
            trapped.append(room)

    return trapped


# ---------- Step 1: ask ----------


def ask(question: str, choices: list[str]) -> str | None:
    """Step 1. Ask the player a question, and return their choice.

    Pause with interrupt({'question': question, 'choices': choices}).
    The answer is whatever the player typed. Compare it with each choice,
    ignoring case and spaces at either end, and return the choice it
    matches, written as it is in choices. If it matches none of them,
    ask again, the same way, until it does.

    Ask at most MAX_ATTEMPTS times in all. If no answer matches, stop
    asking and return None."""
    for attempt in range(MAX_ATTEMPTS):
        answer = interrupt({'question': question, 'choices': choices})
        for choice in choices:
            if answer.strip().lower() == choice.lower():
                return choice

    return None


# ---------- Step 2: the tools that ask ----------


@tool
def ask_player(question: str, choices: list[str], runtime: GameRuntime) -> str:
    """Ask the player to choose, when the story needs a real decision.
    question is one short sentence, and choices are two to four short
    answers, like ['force the door', 'look for a key', 'leave']."""

    # The docstring above is for the model, so your instructions are here.
    #
    # If may_ask(runtime) is False, return ONE_AT_A_TIME.
    # Otherwise ask the player with ask(). If it returns None, return
    # NO_ANSWER. If not, return
    #     f'The player chose: {choice}'
    if not may_ask(runtime):
        return ONE_AT_A_TIME

    choice = ask(question, choices)
    if choice is None:
        return NO_ANSWER

    return f'The player chose: {choice}'


@tool
def go(directions: str, runtime: GameRuntime) -> Command | str:
    """Walk the hero along a route. directions is one or more of north,
    south, east and west, separated by spaces, like 'north east'."""

    # This replaces week 5's go tool. Your instructions:
    #
    # If may_ask(runtime) is False, return ONE_AT_A_TIME.
    # For each room in trapped_rooms(runtime.state['explorer'], directions),
    # ask the player, with YES_OR_NO as the choices:
    #     f'There is a trap in {name}. You will lose {trap} HP. Go in anyway?'
    # where name is MAP[room]['name'], and trap is MAP[room]['trap'].
    # If the answer is anything but 'yes' (a no, or None), return STAYED_PUT.
    # Then play the move as week 5 did: game_master.play(f'go {directions}', runtime)
    if not may_ask(runtime):
        return ONE_AT_A_TIME

    for room in trapped_rooms(runtime.state['explorer'], directions):
        name, trap = MAP[room]['name'], MAP[room]['trap']
        question = f'There is a trap in {name}. You will lose {trap} HP. Go in anyway?'
        if ask(question, YES_OR_NO) != 'yes':
            return STAYED_PUT

    return game_master.play(f'go {directions}', runtime)


CHOICE_TOOLS = [
    game_master.look,
    go,
    game_master.search,
    game_master.buy,
    game_master.use,
    game_master.rest,
    ask_player,
]


# ---------- Done for you: the game master, with the new tools ----------


def choosing_game_master(state: GameState, runtime: Runtime[game_master.Context]) -> dict:
    """Done for you. Week 5's game_master node, with CHOICE_TOOLS."""
    model = runtime.context.model.bind_tools(CHOICE_TOOLS)
    reply = model.invoke([SystemMessage(CHOICES_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def build_game_master() -> CompiledStateGraph:
    """Done for you. Week 5's agent loop, with the new node and tools."""
    builder = StateGraph(GameState, context_schema=game_master.Context)
    retry = RetryPolicy(max_attempts=3, initial_interval=0.1)
    builder.add_node('game_master', choosing_game_master, retry_policy=retry)
    builder.add_node('tools', ToolNode(CHOICE_TOOLS))
    builder.add_edge(START, 'game_master')
    builder.add_conditional_edges('game_master', tools_condition)
    builder.add_edge('tools', 'game_master')
    return builder.compile()


def take_turn(explorer: Explorer, text: str, model: BaseChatModel) -> tuple[Explorer, str]:
    """Done for you. Week 5's take_turn, with the new game master.

    When a tool asks the player, the interrupt goes up through play_turn
    and pauses the whole turn. On resume, the game master's loop picks up
    from its own save, so the first state it streams is the one from
    before the question. Its steps were printed then, so they're skipped."""
    start = {'explorer': explorer, 'messages': [HumanMessage(text)]}
    config = {'recursion_limit': game_master.RECURSION_LIMIT}
    context = game_master.Context(model=model)
    result, shown = start, None
    try:
        for result in build_game_master().stream(
            start, config, context=context, stream_mode='values'
        ):
            if shown is None:
                # The first state is the input, or the save from before a
                # question. Either way, nothing in it needs printing.
                shown = len(result['messages'])

            for message in result['messages'][shown:]:
                game_master.show_step(message)

            shown = len(result['messages'])
    except GraphRecursionError:
        return explorer, game_master.LOST_THREAD

    return result['explorer'], result['messages'][-1].text


def play_turn(state: SaveState, runtime: Runtime[Context]) -> dict:
    """Done for you. Week 6's play_turn, with the new take_turn."""
    explorer, action = state['explorer'], state['action']
    model = runtime.context.model
    if model:
        explorer, reply = take_turn(explorer, action, model)
        return {'explorer': explorer, 'reply': reply}

    lines_before = len(explorer['log'])
    explorer = explore_turn(explorer, action)
    return {'explorer': explorer, 'reply': '\n'.join(explorer['log'][lines_before:])}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. Week 6's turn graph, with the new play_turn. The
    week 6 functions new_game(), load_game() and undo() work on it too."""
    builder = StateGraph(SaveState, context_schema=Context)
    builder.add_node(play_turn)
    builder.add_edge(START, 'play_turn')
    builder.add_edge('play_turn', END)
    return builder.compile(checkpointer=checkpointer)


def show_question(question: dict) -> str:
    """Done for you. A question as the player sees it, with its choices."""
    return f'{question['question']} ({' / '.join(question['choices'])})'


# ---------- Step 3: play and answer ----------


def play(graph: CompiledStateGraph, slot: str, action: str, model: BaseChatModel | None) -> str:
    """Step 3a. Play one turn in the slot, as week 6's play() did: invoke
    {'action': action} with the slot's config and context=Context(model=model).

    If the turn paused to ask something, the result has an '__interrupt__'
    list. Return show_question() of the first interrupt's value. If not,
    return the reply."""
    result = graph.invoke({'action': action}, slot_config(slot), context=Context(model=model))
    if '__interrupt__' in result:
        return show_question(result['__interrupt__'][0].value)

    return result['reply']


def answer(graph: CompiledStateGraph, slot: str, reply: str, model: BaseChatModel | None) -> str:
    """Step 3b. Answer the question the slot is waiting on, by invoking
    Command(resume=reply), with the slot's config and the same context.
    Return what play() would: the next question, or the reply."""
    result = graph.invoke(Command(resume=reply), slot_config(slot), context=Context(model=model))
    if '__interrupt__' in result:
        return show_question(result['__interrupt__'][0].value)

    return result['reply']


# ---------- Step 4: a question that waits ----------


def waiting_question(graph: CompiledStateGraph, slot: str) -> dict | None:
    """Step 4. The question the slot is waiting on, or None.

    Read it with graph.get_state(): the snapshot's .interrupts is a tuple
    of the interrupts it's waiting on. Return the first one's value (the
    dict with 'question' and 'choices'), or None if there are none."""
    snapshot = graph.get_state(slot_config(slot))
    if not snapshot.interrupts:
        return None

    return snapshot.interrupts[0].value
