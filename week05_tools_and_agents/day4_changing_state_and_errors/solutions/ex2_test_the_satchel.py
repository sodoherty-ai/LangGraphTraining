"""Day 4, exercise 2: test the satchel. (Reference solution)

A smaller satchel, with just pick_up, is done. Your job is to write the
checks that prove it works, with a fake model that calls the tool.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from dataclasses import dataclass

from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Command

SATCHEL_PROMPT = 'You help a player pack their satchel. Use pick_up for each item.'
SATCHEL_SIZE = 3


# ---------- The satchel. Done for you, don't change it. ----------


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


def packer(state: SatchelState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools([pick_up])
    reply = model.invoke([SystemMessage(SATCHEL_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(SatchelState, context_schema=Context)
    builder.add_node(packer)
    builder.add_node('tools', ToolNode([pick_up]))
    builder.add_edge(START, 'packer')
    builder.add_conditional_edges('packer', tools_condition)
    builder.add_edge('tools', 'packer')
    return builder.compile()


# ---------- Helpers for your checks. Done for you. ----------


class FakeToolModel(GenericFakeChatModel):
    """GenericFakeChatModel can't bind tools. This one can: its replies are
    already written, so there's nothing to do."""

    def bind_tools(self, tools, **kwargs):
        return self


def asks_to_pick_up(item: str) -> AIMessage:
    """A reply that calls pick_up, the way a real model's would."""
    call = {'name': 'pick_up', 'args': {'item': item}, 'id': 'call_1'}
    return AIMessage(content='', tool_calls=[call])


def pack(build_graph, satchel: list[str], replies: list) -> dict:
    """Run a graph from build_graph() with a fake model giving these
    replies, starting with this satchel. Returns the result."""
    model = FakeToolModel(messages=iter(replies))
    start = {'messages': [HumanMessage('Pack my things')], 'satchel': satchel}
    return build_graph().invoke(start, context=Context(model=model))


# ---------- Your checks ----------
#
# Each check is given a build_graph function. The tests run your checks on
# the real satchel, where they must pass, and on broken copies, where they
# must catch the bug. Here's one done for you, as an example.


def check_the_answer_is_the_last_message(build_graph) -> None:
    """After the tools, the model's last reply ends the run."""
    result = pack(build_graph, [], [asks_to_pick_up('rope'), 'Your rope is packed.'])
    assert result['messages'][-1].text == 'Your rope is packed.'


def check_pick_up_fills_the_satchel(build_graph) -> None:
    """Picking up an item puts it in the satchel.

    Start with an empty satchel. The fake model asks to pick up a rope,
    then says anything. Assert the result's satchel is ['rope'].
    """
    result = pack(build_graph, [], [asks_to_pick_up('rope'), 'Done.'])
    assert result['satchel'] == ['rope']


def check_a_full_satchel_says_so(build_graph) -> None:
    """A full satchel stays the same, and the tool says it's full.

    Start with SATCHEL_SIZE items in the satchel, and ask to pick up one
    more. Assert the satchel hasn't changed, and that the ToolMessage
    (the last message with type 'tool') has 'full' in its text.
    """
    full = ['map', 'bread', 'lantern']
    result = pack(build_graph, full, [asks_to_pick_up('rope'), 'No room.'])
    assert result['satchel'] == full
    tool_messages = [message for message in result['messages'] if message.type == 'tool']
    assert 'full' in tool_messages[-1].text
