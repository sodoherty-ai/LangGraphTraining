"""Day 2, exercise 2: the night watch.

The same loop, with the prebuilt tools_condition router, and a step limit
in case the watchman never stops checking.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from dataclasses import dataclass

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

WATCH_PROMPT = (
    'You are Hob, the night watchman of Lanternfell. Use check_gate to check a gate. '
    'Check each gate the captain asks about once, then report in one or two sentences.'
)
GATES = {'north': 'locked', 'south': 'locked', 'river': 'left open'}
RECURSION_LIMIT = 10
GIVE_UP = 'Hob loses count of the gates, and goes to bed.'


@tool
def check_gate(gate: str) -> str:
    """Check one of the town's gates. gate is north, south or river."""
    if gate not in GATES:
        return f'There is no {gate} gate.'

    return f'The {gate} gate is {GATES[gate]}.'


TOOLS = [check_gate]


@dataclass
class Context:
    model: BaseChatModel


def watchman(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Done for you. The same agent node as exercise 1."""
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(WATCH_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    """The loop from exercise 1, but use the prebuilt tools_condition as
    the router after 'watchman', instead of writing your own:

        START -> watchman
        watchman -> (tools_condition) -> tools or END
        tools -> watchman
    """

    # TODO
    builder = StateGraph(MessagesState, context_schema=Context)
    return builder.compile()


def ask(model: BaseChatModel, question: str) -> str:
    """Run the graph with the question, and return the text of the last
    message.

    Invoke with the config {'recursion_limit': RECURSION_LIMIT}. If it
    raises GraphRecursionError, return GIVE_UP instead.
    """

    # TODO
    return ''


if __name__ == '__main__':
    print(ask(get_model(), 'Hob, are the north gate and the river gate secure?'))
