"""Day 2, exercise 2: the apothecary. (Reference solution)

At the apothecary, the herbalist sells herbs, and the healer treats
wounds. Customers see the herbalist first. The agents and their handoff
tools are done for you. Write build_graph(), which joins them up.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_apothecary.py
"""

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from grafholt.llm import get_model

CUSTOMER = 'A wolf bit my arm on the road. Can someone look at it?'
HERBS = {'sage': 1, 'mint': 1, 'willow bark': 3}

HERBALIST_PROMPT = (
    'You are the herbalist at the Grafholt apothecary. You sell herbs. Use herb_price for '
    "prices, and never guess one. If the customer has a wound or is sick, don't answer it "
    'yourself: call transfer_to_healer straight away, and the healer takes over. Never just '
    'say you will pass them on. Otherwise answer in one or two sentences.'
)
HEALER_PROMPT = (
    'You are the healer at the Grafholt apothecary. You treat wounds. Use treat to tend one. '
    "If the customer only wants herbs, don't answer it yourself: call transfer_to_herbalist "
    'straight away, and the herbalist takes over. Never just say you will pass them on. '
    'Otherwise answer in one or two sentences.'
)


@tool
def herb_price(herb: str) -> str:
    """What a bunch of a herb costs, in gold: sage, mint or willow bark."""
    gold = HERBS.get(herb.strip().lower())
    return f'{herb}: {gold} gold a bunch.' if gold else f'No {herb} today.'


@tool
def treat(wound: str) -> str:
    """Clean and bind a wound. It costs 4 gold."""
    return f'The {wound} is cleaned and bound, for 4 gold. Rest for a day.'


def make_handoff(agent_name: str):
    """Done for you. A handoff tool, as in the stables."""

    @tool(f'transfer_to_{agent_name}', description=f'Pass the customer to the {agent_name}.')
    def handoff(runtime: ToolRuntime) -> Command:
        done = ToolMessage(
            f'Passed to the {agent_name}. You are the {agent_name} now: answer the customer yourself, with your own tools.',
            tool_call_id=runtime.tool_call_id,
            name=f'transfer_to_{agent_name}',
        )
        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={'messages': [runtime.state['messages'][-1], done]},
        )

    return handoff


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    """Build and compile the apothecary, with MessagesState:

    1. Make two agents with create_agent(). The herbalist has herb_price
       and make_handoff('healer'), system_prompt=HERBALIST_PROMPT and
       name='herbalist'. The healer has treat and make_handoff('herbalist'),
       HEALER_PROMPT and name='healer'.
    2. Add each as a node, with the same name. Give each destinations=,
       a tuple of the one node it can hand off to.
    3. Edges: START to herbalist, and from each agent to END, for when it
       answers without handing off."""
    herbalist = create_agent(
        model,
        [herb_price, make_handoff('healer')],
        system_prompt=HERBALIST_PROMPT,
        name='herbalist',
    )
    healer = create_agent(
        model,
        [treat, make_handoff('herbalist')],
        system_prompt=HEALER_PROMPT,
        name='healer',
    )

    builder = StateGraph(MessagesState)
    builder.add_node('herbalist', herbalist, destinations=('healer',))
    builder.add_node('healer', healer, destinations=('herbalist',))
    builder.add_edge(START, 'herbalist')
    builder.add_edge('herbalist', END)
    builder.add_edge('healer', END)
    return builder.compile()


def main() -> None:
    print(f'Customer: {CUSTOMER}')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(CUSTOMER)]})
    for message in result['messages'][1:]:
        if message.type == 'tool':
            print(f'    ({message.text})')
        elif message.tool_calls:
            for call in message.tool_calls:
                print(f'  {message.name} calls {call["name"]}')
        elif message.text:
            print(f'  {message.name}: {message.text}')


if __name__ == '__main__':
    main()
