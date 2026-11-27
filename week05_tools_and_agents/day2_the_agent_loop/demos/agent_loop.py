"""Day 2 demo: the agent loop.

Run it from this day's folder, after setting up .env:
    uv run demos/agent_loop.py

The model calls tools, sees the results, and decides what to do next,
round and round until it has an answer. The numbered comments match the
lesson.
"""

import random
from dataclasses import dataclass
from typing import Literal

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from hollowmere.llm import get_model

SYSTEM_PROMPT = (
    'You are the dice keeper at the Sleeping Fox. Use the roll_dice tool for every roll, '
    'one roll at a time. When you are done, sum up the rolls in one short sentence.'
)


@tool
def roll_dice(sides: int) -> int:
    """Roll one die and return the result. sides is how many sides it has,
    like 6 or 20."""
    return random.randint(1, sides)


TOOLS = [roll_dice]


@dataclass
class Context:
    model: BaseChatModel


# 1. The agent node is a chat node, like week 4's, with the tools bound.
def agent(state: MessagesState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(SYSTEM_PROMPT)] + state['messages'])
    return {'messages': [reply]}


# 2. The router looks at the last message. If the model asked for tools,
#    go and run them. If not, the model has answered, and the run is over.
def route_after_agent(state: MessagesState) -> Literal['tools', '__end__']:
    if state['messages'][-1].tool_calls:
        return 'tools'
    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(agent)
    # 3. ToolNode runs every tool call in the last message, and adds a
    #    ToolMessage for each. It's the loop you wrote by hand yesterday.
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'agent')
    builder.add_conditional_edges('agent', route_after_agent)
    # 4. After the tools, back to the agent. This edge makes the loop.
    builder.add_edge('tools', 'agent')
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    question = 'Roll a d20. If it comes up under 10, roll it again. Then tell me how I did.'
    result = graph.invoke(
        {'messages': [HumanMessage(question)]}, context=Context(model=get_model())
    )

    # 5. Every step of the loop is in the messages.
    for message in result['messages']:
        if message.type == 'ai' and message.tool_calls:
            print('Agent asks:', [(call['name'], call['args']) for call in message.tool_calls])
        elif message.type == 'tool':
            print('Tool says: ', message.text)
        elif message.type == 'human':
            print('You:       ', message.text)
        else:
            print('Agent:     ', message.text)
