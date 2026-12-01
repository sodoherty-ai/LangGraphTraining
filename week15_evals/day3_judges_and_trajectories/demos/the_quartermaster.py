"""Day 3 demo: the quartermaster.

Run it from this day's folder, after setting up .env:
    uv run demos/the_quartermaster.py

The quartermaster of Grafholt, a model with three tools, hands out
gear. An answer can sound right even when the steps behind it were
wrong: gear handed out without checking the stock, or a receipt never
written. So this eval checks the path the agent took, its trajectory,
as well as where it ended up. The numbered comments match the lesson.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from grafholt.evals import evaluate, print_report
from grafholt.llm import get_model

STOCK = {'lantern': 4, 'rope': 0, 'shield': 2}
QUARTERMASTER_PROMPT = (
    'You are the quartermaster of Grafholt. When someone asks for an item: first call '
    'check_stock. If it is in stock, call reserve, then write_receipt. If it is out of '
    'stock, say so, and call nothing else. Then answer in one short sentence.'
)

# 2. The reference is the list of tools a good quartermaster would call, in order.
DATASET = [
    {
        'inputs': {'request': 'I need a lantern for the crypt.'},
        'reference_outputs': {'tools': ['check_stock', 'reserve', 'write_receipt']},
    },
    {
        'inputs': {'request': 'Can I have some rope?'},
        'reference_outputs': {'tools': ['check_stock']},
    },
    {
        'inputs': {'request': 'A shield, please.'},
        'reference_outputs': {'tools': ['check_stock', 'reserve', 'write_receipt']},
    },
]


@tool
def check_stock(item: str) -> str:
    """How many of an item are in the stores. item is its name, like 'lantern'."""
    count = STOCK.get(item.strip().lower(), 0)
    return f'{count} in stock' if count else 'out of stock'


@tool
def reserve(item: str) -> str:
    """Set an item aside for the person asking. item is its name."""
    return f'one {item} set aside'


@tool
def write_receipt(item: str) -> str:
    """Write a receipt for an item handed out. item is its name."""
    return f'receipt written for one {item}'


TOOLS = [check_stock, reserve, write_receipt]


@dataclass
class Context:
    model: BaseChatModel


def quartermaster(state: MessagesState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(QUARTERMASTER_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def route_after_quartermaster(state: MessagesState) -> Literal['tools', '__end__']:
    if state['messages'][-1].tool_calls:
        return 'tools'

    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(quartermaster)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'quartermaster')
    builder.add_conditional_edges('quartermaster', route_after_quartermaster)
    builder.add_edge('tools', 'quartermaster')
    return builder.compile()


# 1. The trajectory: the name of every tool the model called, in order.
def tools_called(messages: list[BaseMessage]) -> list[str]:
    names = []
    for message in messages:
        if isinstance(message, AIMessage):
            names += [call['name'] for call in message.tool_calls]

    return names


# 3. Strict: the same tools, in the same order, nothing more.
def exact_steps(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    same = outputs['tools'] == reference_outputs['tools']
    return {'key': 'exact_steps', 'score': same, 'comment': f'called {outputs["tools"]}'}


# 3. Unordered: the same tools, as many times each, in any order.
#    Counter counts how often each name appears, and two Counters are equal
#    when every name appears as often in both.
def same_tools(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    same = Counter(outputs['tools']) == Counter(reference_outputs['tools'])
    return {'key': 'same_tools', 'score': same, 'comment': f'called {outputs["tools"]}'}


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())

    def target(inputs: dict) -> dict:
        result = graph.invoke({'messages': [HumanMessage(inputs['request'])]}, context=context)
        return {'tools': tools_called(result['messages']), 'answer': result['messages'][-1].text}

    print_report(evaluate(target, DATASET, [exact_steps, same_tools]))


if __name__ == '__main__':
    main()
