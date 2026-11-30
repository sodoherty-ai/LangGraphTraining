"""Day 2, exercise 2: the fortune teller. (Reference solution)

At the harvest fair, visitors make a wish and the fortune teller reads
their future in her cards. She's a graph of her own, with a model, and a
context of her own: the model and her deck of cards. The fair's context
only has the model. Your node builds her context from the fair's, and
translates the wish in and the fortune out.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_fortune_teller.py
"""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

CARDS = ['the Lantern', 'the Ferryman', 'the Hollow Crow', 'the Open Gate']
TELLER_PROMPT = (
    'You are the fortune teller at the Lanternfell harvest fair. Read the card drawn '
    'for the visitor, and tell their fortune in one or two kind, mysterious sentences. '
    'Mention the card by name.'
)


@dataclass
class TellerContext:
    model: BaseChatModel
    cards: list[str]


class TellerState(TypedDict):
    question: str
    card: str
    fortune: str


def draw_card(state: TellerState, runtime: Runtime[TellerContext]) -> dict:
    """Done for you. The same question always draws the same card."""
    cards = runtime.context.cards
    return {'card': cards[len(state['question']) % len(cards)]}


def read_card(state: TellerState, runtime: Runtime[TellerContext]) -> dict:
    """Done for you. The model reads the card."""
    asked = f'The card: {state["card"]}\nThe visitor asks: {state["question"]}'
    reply = runtime.context.model.invoke([SystemMessage(TELLER_PROMPT), HumanMessage(asked)])
    return {'fortune': reply.text}


def build_teller() -> CompiledStateGraph:
    """Done for you. START -> draw_card -> read_card -> END"""
    builder = StateGraph(TellerState, context_schema=TellerContext)
    builder.add_node(draw_card)
    builder.add_node(read_card)
    builder.add_edge(START, 'draw_card')
    builder.add_edge('draw_card', 'read_card')
    builder.add_edge('read_card', END)
    return builder.compile()


@dataclass
class FairContext:
    model: BaseChatModel


class FairState(TypedDict):
    visitor: str
    wish: str
    fortune: str


def visit_teller(state: FairState, runtime: Runtime[FairContext]) -> dict:
    """A node. The visitor sees the fortune teller.

    1. Make her context: TellerContext with the fair's model
       (runtime.context.model), and CARDS.
    2. Invoke build_teller() with {'question': the visitor's wish}, and
       pass her context with context=...
    3. Return {'fortune': ...} with the fortune from her result."""
    context = TellerContext(model=runtime.context.model, cards=CARDS)
    result = build_teller().invoke({'question': state['wish']}, context=context)
    return {'fortune': result['fortune']}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> visit_teller -> END"""
    builder = StateGraph(FairState, context_schema=FairContext)
    builder.add_node(visit_teller)
    builder.add_edge(START, 'visit_teller')
    builder.add_edge('visit_teller', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()
    context = FairContext(model=get_model())
    wish = input('Make a wish, like: will I find my lost ring? ').strip()
    result = graph.invoke({'visitor': 'you', 'wish': wish or 'what lies ahead?'}, context=context)
    print(f'\nThe fortune teller: {result["fortune"]}')


if __name__ == '__main__':
    main()
