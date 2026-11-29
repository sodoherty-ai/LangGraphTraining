"""Day 3, exercise 2: a shop order that checks itself. (Reference solution)

The state is a Pydantic model. Write two validators so that a bad order
is refused before any node runs.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, field_validator

PRICES = {'torch': 5, 'rope': 8, 'potion': 12}


class OrderState(BaseModel):
    item: str
    quantity: int = 1
    total: int = 0

    @field_validator('item')
    @classmethod
    def item_is_for_sale(cls, value: str) -> str:
        """If `value` isn't a key in PRICES, raise ValueError(f'we do not sell {value}').
        Otherwise return `value`."""
        if value not in PRICES:
            raise ValueError(f'we do not sell {value}')

        return value

    @field_validator('quantity')
    @classmethod
    def quantity_in_range(cls, value: int) -> int:
        """If `value` is less than 1 or more than 10, raise
        ValueError('quantity must be from 1 to 10'). Otherwise return `value`."""
        if not 1 <= value <= 10:
            raise ValueError('quantity must be from 1 to 10')

        return value


def price_order(state: OrderState) -> dict:
    return {'total': PRICES[state.item] * state.quantity}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(OrderState)
    builder.add_node(price_order)
    builder.add_edge(START, 'price_order')
    builder.add_edge('price_order', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    print(graph.invoke({'item': 'rope', 'quantity': 3}))
    print(graph.invoke({'item': 'dragon', 'quantity': 1}))
