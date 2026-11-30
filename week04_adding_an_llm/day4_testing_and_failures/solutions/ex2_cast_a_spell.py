"""Day 4, exercise 2: cast a spell. (Reference solution)

The model turns the player's words into a Spell. When it can't, the
graph says so politely instead of crashing.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from dataclasses import dataclass
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy
from pydantic import BaseModel, Field

from lanternfell.llm import get_model

SPELL_PROMPT = 'Work out which spell the player wants to cast, and at what.'

FIZZLE = 'The magic fizzles. Try naming a spell and a target.'


class Spell(BaseModel):
    """A spell the player wants to cast."""

    name: Literal['fireball', 'frost', 'heal'] = Field(description='Which spell')
    target: str = Field(description='Who or what the spell is aimed at')


class SpellState(TypedDict, total=False):
    words: str
    spell: Spell | None
    result: str


@dataclass
class Context:
    model: BaseChatModel


def understand(state: SpellState, runtime: Runtime[Context]) -> dict:
    """Turn the words into a Spell, safely.

    1. Wrap the model with with_structured_output(Spell, include_raw=True)
    2. Invoke it with SPELL_PROMPT as a SystemMessage, then the words as
       a HumanMessage
    3. If the result's 'parsed' is None, return {'spell': None}
       Otherwise return {'spell': result['parsed']}
    """
    reader = runtime.context.model.with_structured_output(Spell, include_raw=True)
    result = reader.invoke([SystemMessage(SPELL_PROMPT), HumanMessage(state['words'])])
    if result['parsed'] is None:
        return {'spell': None}

    return {'spell': result['parsed']}


def cast(state: SpellState) -> dict:
    """Done for you. Describe the spell, or fizzle if there isn't one."""
    spell = state['spell']
    if spell is None:
        return {'result': FIZZLE}

    return {'result': f'You cast {spell.name} at {spell.target}!'}


def build_graph() -> CompiledStateGraph:
    """Add understand with a retry policy: 3 attempts in all, with a short
    first wait so the tests run quickly:

        retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1)

    The rest is done."""
    builder = StateGraph(SpellState, context_schema=Context)
    builder.add_node(
        understand, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1)
    )
    builder.add_node(cast)
    builder.add_edge(START, 'understand')
    builder.add_edge('understand', 'cast')
    builder.add_edge('cast', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    context = Context(model=get_model())
    for words in ['Burn that goblin to a crisp!', 'Fix up my poor horse', 'Make it rain soup']:
        print(graph.invoke({'words': words}, context=context)['result'])
