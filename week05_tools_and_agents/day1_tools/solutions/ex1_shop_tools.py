"""Day 1, exercise 1: shop tools. (Reference solution)

Turn two plain functions into tools the shopkeeper's model can use.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain.tools import tool

PRICES = {'torch': 5, 'rope': 8, 'potion': 12}


@tool
def price_of(item: str) -> str:
    """Look up the price of one item in the shop. item is the item's name,
    like torch, rope or potion."""
    if item not in PRICES:
        return f"The shop doesn't sell {item}."

    return f'A {item} costs {PRICES[item]} gold.'


@tool
def total_cost(item: str, quantity: int) -> str:
    """Work out what several of one item cost altogether. item is the
    item's name, and quantity is how many the customer wants."""
    if item not in PRICES:
        return f"The shop doesn't sell {item}."

    return f'{quantity} x {item} costs {PRICES[item] * quantity} gold.'


if __name__ == '__main__':
    for shop_tool in [price_of, total_cost]:
        print(shop_tool.name, shop_tool.args)
        print('  ', shop_tool.description)
    print(price_of.invoke({'item': 'rope'}))
    print(total_cost.invoke({'item': 'potion', 'quantity': 3}))
    print(price_of.invoke({'item': 'dragon'}))
