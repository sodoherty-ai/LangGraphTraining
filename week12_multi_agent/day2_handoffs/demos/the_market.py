"""Day 2 demo: the market.

Run it from this day's folder, after setting up .env:
    uv run demos/the_market.py

Two stalls at Grafholt market: the baker's and the cheesemaker's. There
is no supervisor. Customers come to the baker's stall first, and each
stallholder is an agent with a handoff tool, to pass a customer to the
other stall. The numbered comments match the lesson.
"""

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from grafholt.llm import get_model

CUSTOMERS = [
    'Good morning! What does a loaf of rye bread cost?',
    'Hello! How much is a wedge of goat cheese?',
]
BREAD = {'rye': 3, 'white': 2, 'honey cake': 5}
CHEESE = {'goat': 6, 'hard': 4, 'blue': 8}
MAX_HANDOFFS = (
    2  # in one customer's visit, so stallholders can't pass a customer back and forth forever
)

BAKER_PROMPT = (
    'You are Hilde, the baker at Grafholt market. You sell bread and cakes, and nothing '
    'else. When the customer asks about cheese, call transfer_to_cheesemaker at once, and '
    'say nothing yourself: the cheesemaker takes over and answers. Never just tell the '
    'customer to go elsewhere. For bread and cake, call bread_price for the price, never '
    'guess one, and answer in one or two friendly sentences.'
)
CHEESEMAKER_PROMPT = (
    'You are Oskar, the cheesemaker at Grafholt market. You sell cheese, and nothing else. '
    'When the customer asks about bread or cake, call transfer_to_baker at once, and say '
    'nothing yourself: the baker takes over and answers. Never just tell the customer to '
    'go elsewhere. For cheese, always call cheese_price first, even when the baker has '
    'just passed the customer to you, and never guess a price. Then answer in one or two '
    'friendly sentences.'
)


@tool
def bread_price(bread: str) -> str:
    """What a loaf of bread or a cake costs, in gold: rye, white or honey cake."""
    gold = BREAD.get(bread.strip().lower().removesuffix(' bread'))
    return f'{bread}: {gold} gold.' if gold else f'The baker has no {bread}.'


@tool
def cheese_price(cheese: str) -> str:
    """What a wedge of cheese costs, in gold: goat, hard or blue."""
    gold = CHEESE.get(cheese.strip().lower().removesuffix(' cheese'))
    return f'{cheese}: {gold} gold a wedge.' if gold else f'The cheesemaker has no {cheese}.'


def handoffs_so_far(messages: list[BaseMessage]) -> int:
    """How many handoffs there have been since the customer last spoke."""
    count = 0
    for message in reversed(messages):
        if message.type == 'human':
            break

        if message.type == 'tool' and message.name.startswith('transfer_to_'):
            count += 1

    return count


# 1. A handoff tool, made for each agent you can hand off to.
def make_handoff(agent_name: str):
    @tool(f'transfer_to_{agent_name}', description=f'Pass the customer to the {agent_name}.')
    def handoff(runtime: ToolRuntime) -> Command | str:
        # 2. A cap, so two agents can't hand a customer back and forth forever.
        if handoffs_so_far(runtime.state['messages']) >= MAX_HANDOFFS:
            return 'No more handing on. Answer the customer yourself.'

        # 3. The model is waiting for an answer to its tool call, as in week 5.
        done = ToolMessage(
            f'Passed to the {agent_name}. You are the {agent_name} now: answer the customer yourself, with your own tools.',
            tool_call_id=runtime.tool_call_id,
            name=f'transfer_to_{agent_name}',
        )

        # 4. Go to another node of the parent graph, taking the agent's call
        #    and its answer with you.
        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={'messages': [runtime.state['messages'][-1], done]},
        )

    return handoff


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    baker = create_agent(
        model,
        [bread_price, make_handoff('cheesemaker')],
        system_prompt=BAKER_PROMPT,
        name='baker',
    )
    cheesemaker = create_agent(
        model,
        [cheese_price, make_handoff('baker')],
        system_prompt=CHEESEMAKER_PROMPT,
        name='cheesemaker',
    )

    # 5. destinations= lists where each agent can hand off to, since no edge says so.
    builder = StateGraph(MessagesState)
    builder.add_node('baker', baker, destinations=('cheesemaker',))
    builder.add_node('cheesemaker', cheesemaker, destinations=('baker',))

    # 6. Customers start at the baker's. An agent that doesn't hand off is done.
    builder.add_edge(START, 'baker')
    builder.add_edge('baker', END)
    builder.add_edge('cheesemaker', END)
    return builder.compile()


def show(messages: list[BaseMessage]) -> None:
    """Print what each stallholder did, after the customer spoke."""
    for message in messages[1:]:
        if message.type == 'tool':
            print(f'    ({message.text})')
        elif message.tool_calls:
            for call in message.tool_calls:
                print(f'  {message.name} calls {call["name"]}')
        elif message.text:
            print(f'  {message.name}: {message.text}')


def main() -> None:
    graph = build_graph(get_model())
    for words in CUSTOMERS:
        print(f'Customer: {words}')
        result = graph.invoke({'messages': [HumanMessage(words)]})
        show(result['messages'])
        print()


if __name__ == '__main__':
    main()
