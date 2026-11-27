"""Day 4 demo: tools that change the state.

Run it from this day's folder, after setting up .env:
    uv run demos/the_purse.py

The player's gold lives in the graph's state. One tool reads it, and
another changes it by returning a Command. The numbered comments match
the lesson.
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

from hollowmere.llm import get_model

SYSTEM_PROMPT = (
    "You look after the player's purse at the Hollowmere market. Use count_gold to see "
    'how much they have, and spend to pay for each thing they buy, one at a time. '
    'Then tell them what they bought, in one or two sentences.'
)


# 1. The state has the messages, plus the player's gold.
class PurseState(MessagesState):
    gold: int


@dataclass
class Context:
    model: BaseChatModel


# 2. A tool can read the state, through the runtime.
@tool
def count_gold(runtime: ToolRuntime[Context, PurseState]) -> str:
    """Count the gold in the player's purse."""
    return f'The purse holds {runtime.state['gold']} gold.'


# 3. To change the state, a tool returns a Command, just like a node in
#    week 3. The update must include a ToolMessage for this call, because
#    that's the reply the model is waiting for.
@tool
def spend(amount: int, item: str, runtime: ToolRuntime[Context, PurseState]) -> Command | str:
    """Pay for one item. amount is its price in gold, and item is what it is."""
    gold = runtime.state['gold']
    # 4. A failure you expect isn't an error. Return a message, and the
    #    model reads it and tells the player.
    if amount > gold:
        return f'Not enough gold for the {item}. The purse holds {gold} gold.'
    message = f'Paid {amount} gold for the {item}. {gold - amount} gold left.'
    return Command(
        update={
            'gold': gold - amount,
            'messages': [ToolMessage(message, tool_call_id=runtime.tool_call_id)],
        }
    )


TOOLS = [count_gold, spend]


def agent(state: PurseState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(SYSTEM_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(PurseState, context_schema=Context)
    builder.add_node(agent)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'agent')
    builder.add_conditional_edges('agent', tools_condition)
    builder.add_edge('tools', 'agent')
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    request = 'Buy me a meat pie for 3 gold, and then a fur cloak for 9 gold.'
    result = graph.invoke(
        {'messages': [HumanMessage(request)], 'gold': 10}, context=Context(model=get_model())
    )
    for message in result['messages']:
        if message.type == 'tool':
            print('Tool says:', message.text)
    print('Agent:    ', result['messages'][-1].text)
    print('Gold left:', result['gold'])
