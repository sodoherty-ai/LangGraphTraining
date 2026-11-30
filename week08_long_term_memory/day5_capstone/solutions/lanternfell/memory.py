"""Week 8 capstone: characters who remember you. (Reference solution)

The innkeeper at the North Gate greets every hero who sets out, and
remembers how their last adventures ended. Heroes are remembered by name,
in a store that every save slot shares, so start a new game as Ada and
the innkeeper still knows you. The game master can make notes about you
too, and keeps a short story so far, so it never loses the plot.

The turn graph is week 7's, with a store:

    START -> play_turn -> END

Check your work, from week08_long_term_memory/day5_capstone:
    uv run pytest
"""

import sqlite3
from dataclasses import dataclass

from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.store.sqlite import SqliteStore
from langgraph.types import RetryPolicy

from lanternfell import choices, game_master
from lanternfell.explore import MAP, Explorer
from lanternfell.explore import take_turn as explore_turn
from lanternfell.game_master import GameState
from lanternfell.notes import check_note, notes_block
from lanternfell.saves import Context, SaveState, slot_config

MEMORY_FILE = 'lanternfell_memories.sqlite'
MAX_MEMORIES = 20
MAX_STORY = 6  # turns kept word for word, before the oldest are summarised
KEEP = 2  # the newest turns, kept word for word after a summary
NOTED = 'Noted. You will remember this next time.'
NOT_NOTED = 'Not noted: a memory should be a short fact about the hero.'
MEMORY_PROMPT = choices.CHOICES_PROMPT + (
    ' When the player tells you something about their hero worth remembering in '
    'future adventures, like a fear, a friend or a vow, save it with remember_this.'
)
INNKEEPER_PROMPT = (
    'You are Marta, the innkeeper of the Lantern Inn by the North Gate of Lanternfell. '
    'A hero walks in before setting out. Greet them warmly in two or three sentences. '
    'If you remember them, mention something you remember. If not, welcome a new face.'
)
STORY_PROMPT = (
    'Summarise this text adventure so far in three sentences at most, in the past '
    'tense. Keep every place, item, person and promise.'
)


class MemoryState(SaveState):
    """Week 6's SaveState, plus these keys."""

    hero: str  # the hero's name: whose memories these are
    summary: str  # the story so far, summarised
    story: list[str]  # the latest turns, word for word


@dataclass
class MemoryContext(game_master.Context):
    """The game master's context: the model, plus who is playing and the story so far."""

    hero: str = ''
    story: str = ''


# ---------- Step 1: remember and recall ----------


def hero_namespace(hero: str) -> tuple[str, ...]:
    """Step 1a. Where a hero's memories live: ('heroes', name, 'memories'),
    with the name in lower case and no spaces at either end."""
    return ('heroes', hero.strip().lower(), 'memories')


def remember(store: BaseStore, hero: str, text: str) -> None:
    """Step 1b. Save one memory, {'text': text}, in the hero's namespace.

    Use the text itself as the key. Then saving the same memory twice
    (when a tool runs again after a question, as in week 7) replaces it,
    instead of adding a copy."""
    store.put(hero_namespace(hero), text, {'text': text})


def recall(store: BaseStore, hero: str) -> list[str]:
    """Step 1c. The texts of the hero's memories, oldest first.

    Search the hero's namespace with limit=MAX_MEMORIES, and sort the
    items by .created_at: the store this game saves to lists the newest
    first."""
    items = store.search(hero_namespace(hero), limit=MAX_MEMORIES)
    return [item.value['text'] for item in sorted(items, key=lambda item: item.created_at)]


# ---------- Step 2: the innkeeper ----------


def remember_ending(store: BaseStore, hero: str, explorer: Explorer) -> None:
    """Step 2a. When an adventure ends, remember how.

    If the explorer's status is 'escaped', remember
        f'{hero} escaped Lanternfell by the Watchtower, on turn {turn}.'
    If it is 'dead', remember
        f'{hero} died in {place}, on turn {turn}.'
    where place is MAP[room]['name'] for the explorer's room.
    While they're still 'exploring', remember nothing."""
    turn = explorer['turn']
    if explorer['status'] == 'escaped':
        remember(store, hero, f'{hero} escaped Lanternfell by the Watchtower, on turn {turn}.')
    elif explorer['status'] == 'dead':
        place = MAP[explorer['room']]['name']
        remember(store, hero, f'{hero} died in {place}, on turn {turn}.')


def innkeeper_prompt(memories: list[str]) -> str:
    """Done for you. The innkeeper's system prompt, with what she remembers,
    fenced as notes as on day 3."""
    if not memories:
        return INNKEEPER_PROMPT + '\n\nYou have never met this hero before.'

    return f'{INNKEEPER_PROMPT}\n\nWhat you remember about this hero:\n{notes_block(memories)}'


def greet(store: BaseStore, hero: str, model: BaseChatModel | None) -> str:
    """Step 2b. The innkeeper's greeting for a hero setting out.

    Recall the hero's memories. With a model, invoke it with
    [SystemMessage(innkeeper_prompt(memories)), HumanMessage(f'{hero} walks in.')]
    and return the reply's text.

    Without one (model is None), return
        f'Welcome to the Lantern Inn, {hero}. A new face!'
    if there are no memories, and if there are,
        f'Welcome back, {hero}. Last I heard: {memory}'
    where memory is the newest one (the last in the list)."""
    memories = recall(store, hero)
    if model:
        greeting = model.invoke(
            [SystemMessage(innkeeper_prompt(memories)), HumanMessage(f'{hero} walks in.')]
        )
        return greeting.text

    if not memories:
        return f'Welcome to the Lantern Inn, {hero}. A new face!'

    return f'Welcome back, {hero}. Last I heard: {memories[-1]}'


# ---------- Step 3: the game master remembers ----------

# The runtime the game master's tools get, as in week 7.
MemoryRuntime = ToolRuntime[MemoryContext, GameState]


@tool
def remember_this(fact: str, runtime: MemoryRuntime) -> str:
    """Remember one short fact about the player's hero for future
    adventures, like 'Ada is afraid of spiders.'"""

    # The docstring above is for the model, so your instructions are here.
    #
    # Check the fact first with check_note(fact), as on day 3. If it gives
    # None, return NOT_NOTED. If not, remember what check_note() gave back,
    # for the hero in runtime.context.hero, in the store (runtime.store),
    # with your remember(). Return NOTED.
    note = check_note(fact)
    if note is None:
        return NOT_NOTED

    remember(runtime.store, runtime.context.hero, note)
    return NOTED


MEMORY_TOOLS = [*choices.CHOICE_TOOLS, remember_this]


def memory_prompt(memories: list[str], story: str) -> str:
    """Step 3b. The game master's system prompt: MEMORY_PROMPT, then

        '\\n\\nWhat you remember about this hero from earlier adventures:\\n'

    followed by notes_block(memories), if there are any memories. Then, if
    story isn't empty,

        f'\\n\\nThe story so far:\\n{notes_block([story])}'

    Both are fenced as notes, as on day 3: the player wrote part of them.
    """
    prompt = MEMORY_PROMPT
    if memories:
        remembered = notes_block(memories)
        prompt += f'\n\nWhat you remember about this hero from earlier adventures:\n{remembered}'

    if story:
        prompt += f'\n\nThe story so far:\n{notes_block([story])}'

    return prompt


# ---------- Done for you: the game master, with memories ----------


def remembering_game_master(state: GameState, runtime: Runtime[MemoryContext]) -> dict:
    """Done for you. Week 7's game master node, with the memories and the
    story in its prompt, and MEMORY_TOOLS."""
    memories = recall(runtime.store, runtime.context.hero)
    prompt = memory_prompt(memories, runtime.context.story)
    model = runtime.context.model.bind_tools(MEMORY_TOOLS)
    reply = model.invoke([SystemMessage(prompt)] + state['messages'])
    return {'messages': [reply]}


def build_game_master(store: BaseStore) -> CompiledStateGraph:
    """Done for you. Week 7's agent loop, with the new node and tools. It
    gets the turn graph's store, so its node and tools can use it."""
    builder = StateGraph(GameState, context_schema=MemoryContext)
    retry = RetryPolicy(max_attempts=3, initial_interval=0.1)
    builder.add_node('game_master', remembering_game_master, retry_policy=retry)
    builder.add_node('tools', ToolNode(MEMORY_TOOLS))
    builder.add_edge(START, 'game_master')
    builder.add_conditional_edges('game_master', tools_condition)
    builder.add_edge('tools', 'game_master')
    return builder.compile(store=store)


def take_turn(
    explorer: Explorer, text: str, context: MemoryContext, store: BaseStore
) -> tuple[Explorer, str]:
    """Done for you. Week 7's take_turn, with the new game master."""
    start = {'explorer': explorer, 'messages': [HumanMessage(text)]}
    config = {'recursion_limit': game_master.RECURSION_LIMIT}
    result, shown = start, None
    try:
        for result in build_game_master(store).stream(
            start, config, context=context, stream_mode='values'
        ):
            if shown is None:
                shown = len(result['messages'])

            for message in result['messages'][shown:]:
                game_master.show_step(message)

            shown = len(result['messages'])
    except GraphRecursionError:
        return explorer, game_master.LOST_THREAD

    return result['explorer'], result['messages'][-1].text


def story_so_far(summary: str, story: list[str]) -> str:
    """Done for you. The summary and the latest turns, as one text."""
    return '\n\n'.join([summary, *story] if summary else story)


# ---------- Step 4: the story so far ----------


def update_story(summary: str, story: list[str], model: BaseChatModel) -> tuple[str, list[str]]:
    """Step 4. Keep the story short. Returns the new (summary, story).

    If the story has MAX_STORY turns or fewer, return them unchanged.

    If not, summarise all but the last KEEP turns, as on day 4:
    1. The text is those old turns, joined with '\\n\\n'. If there is a
       summary already, put f'Earlier: {summary}\\n\\n' in front.
    2. Invoke the model with [SystemMessage(STORY_PROMPT), HumanMessage(text)].
    3. Return the reply's text as the summary, and the last KEEP turns."""
    if len(story) <= MAX_STORY:
        return summary, story

    text = '\n\n'.join(story[:-KEEP])
    if summary:
        text = f'Earlier: {summary}\n\n{text}'

    written = model.invoke([SystemMessage(STORY_PROMPT), HumanMessage(text)])
    return written.text, story[-KEEP:]


# ---------- Done for you: the turn graph, with a store ----------


def play_turn(state: MemoryState, runtime: Runtime[Context]) -> dict:
    """Done for you. Week 7's play_turn, with memories and the story.

    With a model, the game master plays the turn, knowing the story so
    far, and the turn is added to the story. Either way, if the
    adventure ends this turn, the ending is remembered."""
    explorer, action = state['explorer'], state['action']

    # A save from before week 8 has no hero key, but the name starts the log.
    hero = state.get('hero') or explorer['log'][0].split(' the ')[0]
    model = runtime.context.model
    if model:
        summary, story = state.get('summary', ''), state.get('story', [])
        context = MemoryContext(model=model, hero=hero, story=story_so_far(summary, story))
        explorer, reply = take_turn(explorer, action, context, runtime.store)
        story = story + [f'The player: {action}\nThe game master: {reply}']
        summary, story = update_story(summary, story, model)
        update = {'explorer': explorer, 'reply': reply, 'summary': summary, 'story': story}
    else:
        lines_before = len(explorer['log'])
        explorer = explore_turn(explorer, action)
        reply = '\n'.join(explorer['log'][lines_before:])
        update = {'explorer': explorer, 'reply': reply}

    if state['explorer']['status'] == 'exploring':
        remember_ending(runtime.store, hero, explorer)

    return update


def build_graph(checkpointer: BaseCheckpointSaver, store: BaseStore) -> CompiledStateGraph:
    """Done for you. Week 7's turn graph, compiled with a store as well.
    Week 6's load_game() and undo(), and week 7's play(), answer() and
    waiting_question(), all work on it."""
    builder = StateGraph(MemoryState, context_schema=Context)
    builder.add_node(play_turn)
    builder.add_edge(START, 'play_turn')
    builder.add_edge('play_turn', END)
    return builder.compile(checkpointer=checkpointer, store=store)


def new_game(graph: CompiledStateGraph, slot: str, explorer: Explorer, hero: str) -> None:
    """Done for you. Week 6's new_game(), with the hero's name and an empty story."""
    start = {
        'explorer': explorer,
        'action': '',
        'reply': explorer['log'][0],
        'hero': hero,
        'summary': '',
        'story': [],
    }
    graph.update_state(slot_config(slot), start, as_node='play_turn')


def open_memories(path: str = MEMORY_FILE) -> SqliteStore:
    """Done for you. A store that keeps its memories in the file at path,
    as week 6's open_saves() did for the saves. setup() makes its tables
    the first time. A SqliteStore needs isolation_level=None, so it can
    manage its own transactions."""
    connection = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    store = SqliteStore(connection)
    store.setup()
    return store
