"""Day 2, exercise 1: the alchemist. (Reference solution)

An agent loop, built by hand: the alchemist looks up her ingredients and
brews potions with tools until she can answer.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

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

ALCHEMIST_PROMPT = (
    'You are Esk, the alchemist of Hollowmere. Use list_ingredients to see what is on '
    'your shelf, and brew to mix two ingredients. Only brew what the customer asks for. '
    'Then tell them what you made, in one or two sentences.'
)
SHELF = ['moonmoss', 'ember salt', 'frog spit', 'silverleaf']
RECIPES = {
    frozenset({'moonmoss', 'silverleaf'}): 'a potion of healing',
    frozenset({'ember salt', 'frog spit'}): 'a potion of strength',
    frozenset({'moonmoss', 'frog spit'}): 'a potion of night sight',
}


@tool
def list_ingredients() -> list[str]:
    """List the ingredients on the alchemist's shelf."""
    return SHELF


@tool
def brew(first: str, second: str) -> str:
    """Brew two ingredients together, and say what they made. first and
    second are ingredient names from the shelf."""
    potion = RECIPES.get(frozenset({first, second}))
    if potion is None:
        return f'{first} and {second} fizzle into a grey sludge.'
    return f'{first} and {second} make {potion}.'


TOOLS = [list_ingredients, brew]


@dataclass
class Context:
    model: BaseChatModel


def alchemist(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Bind TOOLS to the model, and invoke it with SystemMessage(ALCHEMIST_PROMPT)
    in front of state['messages']. Return the reply in the messages key."""
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(ALCHEMIST_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def route_after_alchemist(state: MessagesState) -> Literal['tools', '__end__']:
    """Return 'tools' if the last message has tool calls, otherwise END."""
    if state['messages'][-1].tool_calls:
        return 'tools'
    return END


def build_graph() -> CompiledStateGraph:
    """Build the loop, with context_schema=Context:

        START -> alchemist
        alchemist -> (route_after_alchemist) -> tools or END
        tools -> alchemist

    The tools node is ToolNode(TOOLS), added with the name 'tools'.
    """
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(alchemist)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'alchemist')
    builder.add_conditional_edges('alchemist', route_after_alchemist)
    builder.add_edge('tools', 'alchemist')
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    question = 'I need something to see in the dark. Can you make it?'
    result = graph.invoke(
        {'messages': [HumanMessage(question)]}, context=Context(model=get_model())
    )
    for message in result['messages']:
        if message.type == 'ai' and message.tool_calls:
            print('Esk asks:  ', [(call['name'], call['args']) for call in message.tool_calls])
        elif message.type == 'tool':
            print('Tool says: ', message.text)
        elif message.type == 'human':
            print('You:       ', message.text)
        else:
            print('Esk:       ', message.text)
