"""Day 3, exercise 2: the gate guard. (Reference solution)

The model judges what a traveller says at the gate, and a router acts on it.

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
from pydantic import BaseModel, Field

from lanternfell.llm import get_model

GUARD_PROMPT = (
    'You are the guard at the Lanternfell gate. Judge what this traveller says: '
    'are they friendly, a trader, or hostile?'
)


class Judgement(BaseModel):
    """What the gate guard makes of a traveller."""

    intent: Literal['friendly', 'trader', 'hostile'] = Field(
        description='friendly for visitors, trader for anyone selling, hostile for threats'
    )
    reason: str = Field(description='One short sentence explaining the judgement')


class GateState(TypedDict, total=False):
    words: str
    judgement: Judgement
    response: str


@dataclass
class Context:
    model: BaseChatModel


def judge(state: GateState, runtime: Runtime[Context]) -> dict:
    """Ask the model for a Judgement of the traveller's words. Send
    GUARD_PROMPT as a SystemMessage, then the words as a HumanMessage.
    Return the result as {'judgement': ...}."""
    judge_model = runtime.context.model.with_structured_output(Judgement)
    messages = [SystemMessage(GUARD_PROMPT), HumanMessage(state['words'])]
    return {'judgement': judge_model.invoke(messages)}


def route_by_intent(state: GateState) -> Literal['welcome', 'send_to_market', 'raise_alarm']:
    """Return the next node for the judgement's intent:

    'friendly' -> 'welcome'
    'trader'   -> 'send_to_market'
    'hostile'  -> 'raise_alarm'
    """
    intent = state['judgement'].intent
    if intent == 'trader':
        return 'send_to_market'

    if intent == 'hostile':
        return 'raise_alarm'

    return 'welcome'


def welcome(state: GateState) -> dict:
    return {'response': 'Welcome to Lanternfell, traveller.'}


def send_to_market(state: GateState) -> dict:
    return {'response': 'The market is down the hill. Mind the tolls.'}


def raise_alarm(state: GateState) -> dict:
    return {'response': 'Guards! To the gate!'}


def build_graph() -> CompiledStateGraph:
    """Done apart from one line: the conditional edge from 'judge' using
    route_by_intent."""
    builder = StateGraph(GateState, context_schema=Context)
    builder.add_node(judge)
    builder.add_node(welcome)
    builder.add_node(send_to_market)
    builder.add_node(raise_alarm)
    builder.add_edge(START, 'judge')
    builder.add_conditional_edges('judge', route_by_intent)
    builder.add_edge('welcome', END)
    builder.add_edge('send_to_market', END)
    builder.add_edge('raise_alarm', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    context = Context(model=get_model())
    for words in [
        'Good evening! I have come to visit my sister.',
        'Finest silks from the east, cheap!',
        'Open this gate or we burn it down.',
    ]:
        result = graph.invoke({'words': words}, context=context)
        print(f'{words}\n  {result['judgement'].reason}\n  {result['response']}\n')
