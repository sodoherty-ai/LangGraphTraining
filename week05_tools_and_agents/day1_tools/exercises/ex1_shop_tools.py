"""Day 1, exercise 1: shop tools.

Turn two plain functions into tools the shopkeeper's model can use.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain.tools import tool  # noqa: F401 (you'll use this)

PRICES = {'torch': 5, 'rope': 8, 'potion': 12}


def price_of(item: str) -> str:
    # TODO: a tool's docstring is for the model, so your instructions are here.
    # 1. Return the price of one item, as a sentence: 'A rope costs 8 gold.'
    #    If the item isn't in PRICES, return "The shop doesn't sell <item>."
    # 2. Make it a tool with @tool.
    # 3. Give it a docstring written for the model: what the tool does, and
    #    what item should hold.
    return ''


def total_cost(item: str, quantity: int) -> str:
    # TODO: the same three steps.
    # 1. Return what quantity of one item costs altogether, as a sentence:
    #    '3 x potion costs 36 gold.'
    #    If the item isn't in PRICES, return "The shop doesn't sell <item>."
    # 2. Make it a tool.
    # 3. Give it a docstring for the model.
    return ''


if __name__ == '__main__':
    for shop_tool in [price_of, total_cost]:
        print(shop_tool.name, shop_tool.args)
        print('  ', shop_tool.description)
    print(price_of.invoke({'item': 'rope'}))
    print(total_cost.invoke({'item': 'potion', 'quantity': 3}))
    print(price_of.invoke({'item': 'dragon'}))
