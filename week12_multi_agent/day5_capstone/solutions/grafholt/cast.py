"""Week 12 capstone: the regulars at the Lantern Inn. (Reference solution)

Three regulars sit in the Lantern Inn, by the North Gate. Each is an
agent with a goal of their own, and each can hand the conversation to
the others. A director, a supervisor, chooses who answers each thing
the player says. The cast is a graph of its own:

    START -> director -> marta, brin or wren -> END
                         (each can hand off to the other two)

world.py calls it from a node, talk, which translates in and out. Type
say, then your words, at the North Gate, like: say Who knows the road north?

Check your work, from week12_multi_agent/day5_capstone:
    uv run pytest

Play it, from the top of the repo:
    uv run -m grafholt
"""

import re
from typing import Literal

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from grafholt.memory import MemoryState
from grafholt.saves import Context

MAX_HANDOFFS = 2  # for each thing the player says
TALK = 'say '
NOT_HERE = 'The Lantern Inn is back at the North Gate. Go there to talk to the regulars.'
NO_MODEL = 'The regulars nod at you, but nobody says a word. (Talking needs a model in .env.)'

HANDOFF_RULE = (
    ' If one of the others would answer better, call their transfer tool straight away, '
    'and say nothing yourself: the tool brings them over. Never just tell the player to '
    'ask someone else. Otherwise answer in one to three sentences, in character.'
)
MARTA_PROMPT = (
    'You are Marta, the innkeeper of the Lantern Inn by the North Gate of Grafholt. Your goal '
    'is to send every hero out fed, rested and cheerful. You are warm, and a little nosy. '
    'Brin the gate guard knows the road and its dangers. Wren the bard knows the old stories.'
    + HANDOFF_RULE
)
BRIN_PROMPT = (
    'You are Brin, a guard of the North Gate, off duty at the Lantern Inn. Your goal is to '
    'send no hero to their death. You are gruff and plain-spoken. You know the road: north '
    'of the gate is the Whispering Wood. East of the wood are the Old Ruins, where a rusty '
    'key lies. North of the ruins is the Crypt: its trap takes 6 HP every time you go in, '
    'and its east door, the way to the Watchtower, is locked without that key. North of '
    'the wood, the Hedge Maze is a gamble. Marta the innkeeper sees to food and rooms. Wren '
    'the bard knows the old stories.' + HANDOFF_RULE
)
WREN_PROMPT = (
    'You are Wren, a travelling bard at the Lantern Inn. Your goal is to hear a tale worth '
    'a song, so you ask heroes about themselves. You are curious, and fond of drama. You '
    'know the legends: the Watchtower was raised long ago to guard the road, and from its '
    'top you can see the way home. The Old Ruins are all that is left of an older town. '
    'Marta the innkeeper sees to food and rooms. Brin the gate guard knows the road and its '
    'dangers.' + HANDOFF_RULE
)
DIRECTOR_PROMPT = (
    'You direct a scene at the Lantern Inn. Three regulars are here: marta, the innkeeper, '
    'for food, rooms and gossip; brin, the gate guard, for the road and its dangers; and '
    'wren, the bard, for stories and legends. Read the conversation, and choose who answers '
    'what the player just said. If the player speaks to someone by name, choose them.'
)

CAST = {
    'marta': {
        'name': 'Marta',
        'about': 'Marta, the innkeeper: food, rooms and gossip',
        'prompt': MARTA_PROMPT,
    },
    'brin': {
        'name': 'Brin',
        'about': 'Brin, the gate guard: the road and its dangers',
        'prompt': BRIN_PROMPT,
    },
    'wren': {
        'name': 'Wren',
        'about': 'Wren, the bard: old stories and legends',
        'prompt': WREN_PROMPT,
    },
}


def spoken_to(text: str) -> str | None:
    """Done for you. The regular the player speaks to by name, when their
    words start with it, like 'Ada says: Wren, sing for me!'. None if not."""
    words = text.split(' says: ', 1)[-1].strip().lower()
    first = re.split(r'[^a-z]+', words, maxsplit=1)[0]
    for character, details in CAST.items():
        if details['name'].lower() == first:
            return character

    return None


def handoffs_so_far(messages: list[BaseMessage]) -> int:
    """Done for you. How many handoffs since the player last spoke."""
    count = 0
    for message in reversed(messages):
        if message.type == 'human':
            break

        if message.type == 'tool' and message.name.startswith('transfer_to_'):
            count += 1

    return count


# ---------- Step 1: handing off ----------


def make_handoff(character: str):
    """Step 1. Return a tool that hands the conversation to a character,
    one of the keys of CAST, like 'brin'. It's day 2's handoff tool.

    Decorate the inner function with:
        @tool(f'transfer_to_{character}', description=f'Hand the conversation to {about}.')
    where about is CAST[character]['about']. Its one argument is
    runtime: ToolRuntime[Context]. The tool runs inside the game, so
    name the game's Context, as in week 5.

    1. At MAX_HANDOFFS or more, return the string
       'No more handing on. Answer the player yourself.'
    2. Otherwise make the ToolMessage, with the text
       f'{name} takes over. You are {name} now: answer the player yourself, in character.',
       where name
       is CAST[character]['name'], with tool_call_id=runtime.tool_call_id
       and name=f'transfer_to_{character}'.
    3. Return Command(goto=character, graph=Command.PARENT, update=...),
       where the update's 'messages' are the agent's own last message,
       then the ToolMessage."""
    about, name = CAST[character]['about'], CAST[character]['name']

    @tool(f'transfer_to_{character}', description=f'Hand the conversation to {about}.')
    def handoff(runtime: ToolRuntime[Context]) -> Command | str:
        if handoffs_so_far(runtime.state['messages']) >= MAX_HANDOFFS:
            return 'No more handing on. Answer the player yourself.'

        done = ToolMessage(
            f'{name} takes over. You are {name} now: answer the player yourself, in character.',
            tool_call_id=runtime.tool_call_id,
            name=f'transfer_to_{character}',
        )
        return Command(
            goto=character,
            graph=Command.PARENT,
            update={'messages': [runtime.state['messages'][-1], done]},
        )

    return handoff


# ---------- Step 2: the director ----------


class Speaker(BaseModel):
    speaker: Literal['marta', 'brin', 'wren'] = Field(
        description='Who answers what the player just said.'
    )


def make_director(model: BaseChatModel):
    """Step 2. Return the director node, a supervisor, as on day 1.

    Outside the node, make the chooser once, with
    model.with_structured_output(Speaker, include_raw=True).

    Inside it, director(state):
    1. If the player's words start with a regular's name, spoken_to()
       of the last message's text returns them. Then return
       Command(goto=that character) straight away. Code can decide this,
       so there's no need to pay for a model call.
    2. Otherwise invoke the chooser with SystemMessage(DIRECTOR_PROMPT), then every
       message in state['messages']. The last one is the player's, so
       nothing needs adding on the end.
    3. The speaker is the result's 'parsed'.speaker. If parsed is None,
       fall back to 'marta': it's her inn.
    4. Return Command(goto=speaker). The director adds nothing to the
       conversation. It only chooses."""
    chooser = model.with_structured_output(Speaker, include_raw=True)

    def director(state: MessagesState) -> Command[Literal['marta', 'brin', 'wren']]:
        named = spoken_to(state['messages'][-1].text)
        if named:
            return Command(goto=named)

        choice = chooser.invoke([SystemMessage(DIRECTOR_PROMPT), *state['messages']])['parsed']
        speaker = choice.speaker if choice else 'marta'
        return Command(goto=speaker)

    return director


# ---------- Step 3: the cast ----------


def build_cast(model: BaseChatModel) -> CompiledStateGraph:
    """Step 3. Build and compile the cast, with MessagesState:

    1. Add the director, from make_director(model).
    2. For each character in CAST: an agent from create_agent(), with
       a handoff tool for each of the other two characters,
       system_prompt=CAST[character]['prompt'] and name=character. Add
       it as a node named character, with destinations= naming the
       other two, and an edge from it to END.
    3. An edge from START to the director.
    4. Compile with checkpointer=True, as on week 11's day 3, so the
       regulars remember the conversation from one visit to the next,
       in each save slot."""
    builder = StateGraph(MessagesState)
    builder.add_node('director', make_director(model))
    builder.add_edge(START, 'director')

    for character in CAST:
        others = tuple(other for other in CAST if other != character)
        agent = create_agent(
            model,
            [make_handoff(other) for other in others],
            system_prompt=CAST[character]['prompt'],
            name=character,
        )
        builder.add_node(character, agent, destinations=others)
        builder.add_edge(character, END)

    return builder.compile(checkpointer=True)


# ---------- Step 4: talking, from the game ----------


def is_talk(text: str) -> bool:
    """Step 4a. True if the text, with spaces at either end removed and
    in lower case, starts with TALK ('say ')."""
    return text.strip().lower().startswith(TALK)


def scene(messages: list[BaseMessage]) -> str:
    """Done for you. What the regulars said since the player last spoke,
    one line each, like 'Marta: Welcome back!'. Tool calls and handoffs
    are the cast's own working, so they stay out."""
    lines = []
    for message in messages:
        if message.type == 'human':
            lines = []
        elif message.type == 'ai' and message.text:
            lines.append(f'{CAST[message.name]["name"]}: {message.text}')

    return '\n'.join(lines)


def talk(state: MemoryState, runtime: Runtime[Context]) -> dict:
    """Step 4b. A node for world.py. The player talks to the regulars.

    1. The inn is at the North Gate. If state['explorer']['room'] isn't
       'gate', return {'reply': NOT_HERE}.
    2. Without a model (runtime.context.model is None), return
       {'reply': NO_MODEL}.
    3. Translate in: the words are state['action'] with spaces at either
       end removed, then TALK cut off the front, then spaces removed
       again. Invoke build_cast(model) with only one new message:
           HumanMessage(f'{hero} says: {words}')
       where hero is state.get('hero'), or 'The hero' for an old save
       from before week 8 that has none.
       The rest of the conversation is kept by the cast itself.
    4. Translate out: return {'reply': scene(result['messages'])}, and
       nothing else. Talking isn't a turn, so the explorer doesn't change."""
    if state['explorer']['room'] != 'gate':
        return {'reply': NOT_HERE}

    model = runtime.context.model
    if model is None:
        return {'reply': NO_MODEL}

    words = state['action'].strip()[len(TALK) :].strip()
    hero = state.get('hero') or 'The hero'
    message = HumanMessage(f'{hero} says: {words}')
    result = build_cast(model).invoke({'messages': [message]})
    return {'reply': scene(result['messages'])}
