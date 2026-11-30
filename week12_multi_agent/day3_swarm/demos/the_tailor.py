"""Day 3 demo: the tailor's shop.

Run it from this day's folder, after setting up .env:
    uv run demos/the_tailor.py

The tailor makes cloaks, and the dyer colours them. A customer talks to
the shop over three turns. Whoever the customer was last talking to
keeps talking: the shop remembers who that is, in the state's active
key, with a checkpointer. The numbered comments match the lesson.
"""

from typing import Literal

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from grafholt.llm import get_model

CUSTOMER_SAYS = [
    'I need a warm cloak for the winter road. What will it cost?',
    'Lovely. Can it be dyed dark green?',
    'And how long does the dye take to dry?',
]
CLOAK = 15  # gold
DYES = {'green': 3, 'blue': 4, 'red': 5}
MAX_HANDOFFS = 2

TAILOR_PROMPT = (
    'You are the tailor in Grafholt. You make cloaks. Use cloak_price for prices, and never '
    "guess one. If the customer asks about colours or dyes, don't answer it yourself: call "
    'transfer_to_dyer straight away, and the dyer takes over. Never just say you will pass '
    'them on. Otherwise answer in one or two sentences.'
)
DYER_PROMPT = (
    'You are the dyer in Grafholt. You colour cloth. Use dye_price for prices, and never '
    'guess one. A dyed cloak takes two days to dry. If the customer asks about making a '
    "cloak, don't answer it yourself: call transfer_to_tailor straight away, and the tailor "
    'takes over. Never just say you will pass them on. Otherwise answer in one or two '
    'sentences.'
)


@tool
def cloak_price() -> str:
    """What a warm wool cloak costs, in gold."""
    return f'A wool cloak: {CLOAK} gold.'


@tool
def dye_price(colour: str) -> str:
    """What it costs to dye a cloak a colour: green, blue or red."""
    words = colour.strip().lower().split()
    gold = DYES.get(words[-1]) if words else None
    return f'Dyeing it {colour}: {gold} gold.' if gold else f'The dyer has no {colour} dye.'


# 1. The shop's state: the conversation, and who the customer is talking to.
class ShopState(MessagesState):
    active: str


def handoffs_so_far(messages: list[BaseMessage]) -> int:
    """How many handoffs there have been since the customer last spoke."""
    count = 0
    for message in reversed(messages):
        if message.type == 'human':
            break

        if message.type == 'tool' and message.name.startswith('transfer_to_'):
            count += 1

    return count


def make_handoff(agent_name: str):
    @tool(f'transfer_to_{agent_name}', description=f'Pass the customer to the {agent_name}.')
    def handoff(runtime: ToolRuntime) -> Command | str:
        if handoffs_so_far(runtime.state['messages']) >= MAX_HANDOFFS:
            return 'No more handing on. Answer the customer yourself.'

        done = ToolMessage(
            f'Passed to the {agent_name}. You are the {agent_name} now: answer the customer yourself, with your own tools.',
            tool_call_id=runtime.tool_call_id,
            name=f'transfer_to_{agent_name}',
        )

        # 2. A handoff also changes who's active, in the parent's state.
        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={'messages': [runtime.state['messages'][-1], done], 'active': agent_name},
        )

    return handoff


# 3. Every turn starts with whoever is active. A new customer meets the tailor.
def route_to_active(state: ShopState) -> Literal['tailor', 'dyer']:
    return state.get('active', 'tailor')


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    tailor = create_agent(
        model, [cloak_price, make_handoff('dyer')], system_prompt=TAILOR_PROMPT, name='tailor'
    )
    dyer = create_agent(
        model, [dye_price, make_handoff('tailor')], system_prompt=DYER_PROMPT, name='dyer'
    )

    builder = StateGraph(ShopState)
    builder.add_node('tailor', tailor, destinations=('dyer',))
    builder.add_node('dyer', dyer, destinations=('tailor',))
    builder.add_conditional_edges(START, route_to_active)
    builder.add_edge('tailor', END)
    builder.add_edge('dyer', END)

    # 4. A checkpointer keeps the conversation, and who's active, between turns.
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph(get_model())
    config = {'configurable': {'thread_id': 'customer-1'}}
    for words in CUSTOMER_SAYS:
        print(f'Customer: {words}')

        # 5. Only the new words go in. The rest of the conversation is in the save.
        result = graph.invoke({'messages': [HumanMessage(words)]}, config)
        reply = result['messages'][-1]
        print(f'  {reply.name}: {reply.text}')
        print(f'  (active: {result.get("active", "tailor")})\n')

    print(f'Messages kept for this customer: {len(result["messages"])}')


if __name__ == '__main__':
    main()
