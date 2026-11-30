"""Day 1, exercise 2: ask the shopkeeper. (Reference solution)

One round with tools: the model asks for tools, your code runs them, and
the model answers with the results.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from lanternfell.llm import get_model

PRICES = {'torch': 5, 'rope': 8, 'potion': 12}
SHOP_PROMPT = (
    'You are Wren, who runs the shop in Lanternfell. Use your tools to look up prices. '
    'Never guess a price. Answer in one or two friendly sentences.'
)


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


TOOLS = [price_of, total_cost]
TOOLS_BY_NAME = {shop_tool.name: shop_tool for shop_tool in TOOLS}


def run_tool_calls(reply: AIMessage) -> list[ToolMessage]:
    """Run every tool the reply asks for, in order, and return the
    ToolMessages.

    For each call in reply.tool_calls, find the tool with
    TOOLS_BY_NAME[call['name']], and invoke it with the whole call.
    """
    return [TOOLS_BY_NAME[call['name']].invoke(call) for call in reply.tool_calls]


def ask(model: BaseChatModel, question: str) -> str:
    """Ask the shopkeeper a question, with one round of tools.

    1. Bind TOOLS to the model with bind_tools()
    2. Invoke it with SystemMessage(SHOP_PROMPT) and HumanMessage(question)
    3. If the reply has no tool calls, return its text
    4. Otherwise add the reply, then run_tool_calls(reply), to the
       messages, invoke the model again, and return that reply's text
    """
    shopkeeper = model.bind_tools(TOOLS)
    messages = [SystemMessage(SHOP_PROMPT), HumanMessage(question)]
    reply = shopkeeper.invoke(messages)
    if not reply.tool_calls:
        return reply.text

    messages = messages + [reply] + run_tool_calls(reply)
    return shopkeeper.invoke(messages).text


if __name__ == '__main__':
    model = get_model()
    for question in ['How much is a rope?', 'What would three potions and a torch cost me?']:
        print('You: ', question)
        print('Wren:', ask(model, question))
