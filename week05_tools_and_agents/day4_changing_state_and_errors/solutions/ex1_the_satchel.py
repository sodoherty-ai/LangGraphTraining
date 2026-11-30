"""Day 4, exercise 1: the satchel. (Reference solution)

Tools that change what the player carries, by returning a Command.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from dataclasses import dataclass

from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Command

from lanternfell.llm import get_model
from lanternfell.show import run_and_show

SATCHEL_PROMPT = (
    "You help a player pack their satchel. Use pick_up and drop to change what's in it, "
    'one item at a time. Then say what the satchel holds, in one sentence.'
)
SATCHEL_SIZE = 3


class SatchelState(MessagesState):
    satchel: list[str]


@dataclass
class Context:
    model: BaseChatModel


@tool
def pick_up(item: str, runtime: ToolRuntime[Context, SatchelState]) -> Command | str:
    """Put one item in the satchel. item is what to pick up."""
    satchel = runtime.state['satchel']
    if len(satchel) >= SATCHEL_SIZE:
        return f'The satchel is full. Drop something before picking up the {item}.'

    message = f'You put the {item} in your satchel.'
    return Command(
        update={
            'satchel': satchel + [item],
            'messages': [ToolMessage(message, tool_call_id=runtime.tool_call_id)],
        }
    )


@tool
def drop(item: str, runtime: ToolRuntime[Context, SatchelState]) -> Command | str:
    """Take one item out of the satchel. item is what to drop."""
    satchel = runtime.state['satchel']
    if item not in satchel:
        return f"There's no {item} in the satchel."

    kept = list(satchel)
    kept.remove(item)
    message = f'You drop the {item}.'
    return Command(
        update={
            'satchel': kept,
            'messages': [ToolMessage(message, tool_call_id=runtime.tool_call_id)],
        }
    )


TOOLS = [pick_up, drop]


# ---------- Done for you: the agent loop from day 2 ----------


def packer(state: SatchelState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(SATCHEL_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(SatchelState, context_schema=Context)
    builder.add_node(packer)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'packer')
    builder.add_conditional_edges('packer', tools_condition)
    builder.add_edge('tools', 'packer')
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    request = 'Swap the rope for a lantern, and pack some bread too.'
    start = {'messages': [HumanMessage(request)], 'satchel': ['rope', 'map']}
    result = run_and_show(graph, start, context=Context(model=get_model()))
    print('Satchel:', result['satchel'])
