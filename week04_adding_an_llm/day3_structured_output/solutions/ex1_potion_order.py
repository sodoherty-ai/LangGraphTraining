"""Day 3, exercise 1: a potion order. (Reference solution)

Turn a customer's message into a PotionOrder the shop's code can trust.

Check your work, from this day's folder:
    uv run pytest -k ex1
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

ORDER_PROMPT = 'Read the order for the potion shop from this customer message.'

PRICES = {'healing': 12, 'strength': 20, 'invisibility': 50}


class PotionOrder(BaseModel):
    """A customer's order at the potion shop.

    Add three fields, each with a Field(description=...) for the model:

        potion     one of 'healing', 'strength' or 'invisibility' (a Literal)
        quantity   an int, at least 1 (use ge=1 in the Field)
        gift_wrap  a bool, True if they want it wrapped
    """

    potion: Literal['healing', 'strength', 'invisibility'] = Field(
        description='Which potion they want'
    )
    quantity: int = Field(description='How many they want', ge=1)
    gift_wrap: bool = Field(description='True if they want it gift wrapped')


class ShopState(TypedDict, total=False):
    message: str
    order: PotionOrder
    total: int


@dataclass
class Context:
    model: BaseChatModel


def read_order(state: ShopState, runtime: Runtime[Context]) -> dict:
    """Wrap the model with with_structured_output(PotionOrder). Invoke it
    with two messages: ORDER_PROMPT as a SystemMessage, then the customer's
    message as a HumanMessage. Return the result as {'order': ...}."""
    reader = runtime.context.model.with_structured_output(PotionOrder)
    messages = [SystemMessage(ORDER_PROMPT), HumanMessage(state['message'])]
    return {'order': reader.invoke(messages)}


def add_up(state: ShopState) -> dict:
    """Done for you. The price of the potion times the quantity, plus 2
    gold for gift wrap."""
    order = state['order']
    wrap = 2 if order.gift_wrap else 0
    return {'total': PRICES[order.potion] * order.quantity + wrap}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(ShopState, context_schema=Context)
    builder.add_node(read_order)
    builder.add_node(add_up)
    builder.add_edge(START, 'read_order')
    builder.add_edge('read_order', 'add_up')
    builder.add_edge('add_up', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    message = "Three of the red healing ones please, they're a present so wrap them nicely."
    result = graph.invoke({'message': message}, context=Context(model=get_model()))
    print(repr(result['order']))
    print('Total:', result['total'], 'gold')
