"""Day 4, exercise 1: test the fortune teller. (Reference solution)

The fortune teller graph is done. Your job is to write the checks that
prove it works.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

FORTUNE_PROMPT = 'You are Madame Zora, a fortune teller. Tell {name} their fortune in one sentence.'
SIGNATURE = '(Madame Zora)'


# ---------- The fortune teller. Done for you, don't change it. ----------


class FortuneState(TypedDict, total=False):
    name: str
    fortune: str
    signed: str


@dataclass
class Context:
    model: BaseChatModel


def tell_fortune(state: FortuneState, runtime: Runtime[Context]) -> dict:
    reply = runtime.context.model.invoke(FORTUNE_PROMPT.format(name=state['name']))
    return {'fortune': reply.text.strip()}


def sign(state: FortuneState) -> dict:
    return {'signed': f'{state['fortune']} {SIGNATURE}'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(FortuneState, context_schema=Context)
    builder.add_node(tell_fortune)
    builder.add_node(sign)
    builder.add_edge(START, 'tell_fortune')
    builder.add_edge('tell_fortune', 'sign')
    builder.add_edge('sign', END)
    return builder.compile()


# ---------- Your checks ----------
#
# Each check is given a build_graph function. Call it to get a graph, run
# the graph with a GenericFakeChatModel, and assert what should be true.
# The tests run your checks on the real fortune teller, where they must
# pass, and on broken copies, where they must catch the bug.


def check_fortune_is_the_reply(build_graph) -> None:
    """The fortune is exactly what the model said.

    Make a GenericFakeChatModel that replies 'You will find gold.', run the
    graph for any name, and assert that result['fortune'] is that text.
    """
    model = GenericFakeChatModel(messages=iter(['You will find gold.']))
    result = build_graph().invoke({'name': 'Mara'}, context=Context(model=model))
    assert result['fortune'] == 'You will find gold.'


def check_fortune_is_trimmed(build_graph) -> None:
    """Spaces and new lines around the model's reply are removed.

    Make the fake reply '  You will find gold.\\n' and assert the fortune
    is 'You will find gold.'
    """
    model = GenericFakeChatModel(messages=iter(['  You will find gold.\n']))
    result = build_graph().invoke({'name': 'Mara'}, context=Context(model=model))
    assert result['fortune'] == 'You will find gold.'


def check_fortune_is_signed(build_graph) -> None:
    """result['signed'] is the fortune, a space, then SIGNATURE."""
    model = GenericFakeChatModel(messages=iter(['You will find gold.']))
    result = build_graph().invoke({'name': 'Mara'}, context=Context(model=model))
    assert result['signed'] == f'You will find gold. {SIGNATURE}'
