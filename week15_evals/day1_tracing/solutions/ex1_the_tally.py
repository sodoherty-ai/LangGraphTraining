"""Day 1, exercise 1: the tally.

The innkeeper of the Lantern Inn, a model with a tool, tells guests what
a stay costs. The inn's owner wants to know what the innkeeper costs:
how many model calls, how many tool calls, and how many tokens. Write a
callback handler that keeps the tally.

    START -> innkeeper -> tools -> innkeeper -> ... -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it, after setting up .env:
    uv run exercises/ex1_the_tally.py
"""

from dataclasses import dataclass
from typing import Literal

from langchain.tools import tool
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from grafholt.llm import get_model

PRICE_A_NIGHT = 3  # gold pieces
INNKEEPER_PROMPT = (
    'You are the innkeeper of the Lantern Inn in Grafholt. When a guest asks what a stay '
    'costs, call the room_price tool with the number of nights, then answer in one short, '
    'friendly sentence.'
)


@tool
def room_price(nights: int) -> str:
    """The price of a room for some nights. nights is how many nights."""
    return f'{nights * PRICE_A_NIGHT} gold pieces'


TOOLS = [room_price]


class Tally(BaseCallbackHandler):
    """A callback handler that counts what a run costs. LangChain calls
    its methods as the run goes. Every method takes **kwargs, which
    holds the rest of what LangChain passes in, like run_id."""

    def __init__(self):
        self.model_calls = 0
        self.tool_calls: list[str] = []  # each tool's name, in the order they ran
        self.tokens = 0

    def on_chat_model_start(self, serialized, messages, **kwargs):
        """Called just before a chat model is called. Add 1 to
        self.model_calls."""
        self.model_calls += 1

    def on_llm_end(self, response, **kwargs):
        """Called when a model call has finished. The model's reply is
        response.generations[0][0].message. Its usage_metadata is a
        dict with the tokens it used, or None if the model didn't say.
        Add its 'total_tokens' to self.tokens, or nothing if it's None."""
        usage = response.generations[0][0].message.usage_metadata
        if usage:
            self.tokens += usage['total_tokens']

    def on_tool_start(self, serialized, input_str, **kwargs):
        """Called just before a tool runs. serialized is a dict, and
        serialized['name'] is the tool's name. Add it to self.tool_calls."""
        self.tool_calls.append(serialized['name'])

    def summary(self) -> str:
        """Done for you. The tally in one line."""
        tools = ', '.join(self.tool_calls) or 'none'
        return (
            f'{self.model_calls} model calls, {len(self.tool_calls)} tool calls ({tools}), '
            f'{self.tokens} tokens'
        )


@dataclass
class Context:
    model: BaseChatModel


def innkeeper(state: MessagesState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(INNKEEPER_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def route_after_innkeeper(state: MessagesState) -> Literal['tools', '__end__']:
    if state['messages'][-1].tool_calls:
        return 'tools'

    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(innkeeper)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'innkeeper')
    builder.add_conditional_edges('innkeeper', route_after_innkeeper)
    builder.add_edge('tools', 'innkeeper')
    return builder.compile()


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())

    # One tally for every guest, so it adds up the whole evening.
    tally = Tally()
    questions = ['What does a room cost for two nights?', 'And for a whole week?']
    for question in questions:
        result = graph.invoke(
            {'messages': [HumanMessage(question)]}, {'callbacks': [tally]}, context=context
        )
        print(f'Guest: {question}\nInnkeeper: {result["messages"][-1].text}\n')

    print(f'Tally: {tally.summary()}')


if __name__ == '__main__':
    main()
