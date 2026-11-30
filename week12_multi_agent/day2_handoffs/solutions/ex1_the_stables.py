"""Day 2, exercise 1: the stables. (Reference solution)

At the Grafholt stables, the stablehand hires out horses, and the
farrier shoes them. Travellers talk to the stablehand first. Each of
them can pass a traveller to the other, with a handoff tool. Write
make_handoff(), which makes those tools. The rest is done for you.

    START -> stablehand -> END
             stablehand <-> farrier (handoffs)
             farrier -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it, after setting up .env:
    uv run exercises/ex1_the_stables.py
"""

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from grafholt.llm import get_model

TRAVELLER = 'My horse has thrown a shoe. What will a new set cost?'
HIRE = 4  # gold a day
SHOES = 6  # gold for a set
MAX_HANDOFFS = 2

STABLEHAND_PROMPT = (
    'You are the stablehand at Grafholt stables. You hire out horses. Use hire_price for '
    "prices, and never guess one. If the traveller asks about horseshoes, don't answer it "
    'yourself: call transfer_to_farrier straight away, and the farrier takes over. Never '
    'just say you will pass them on. Otherwise answer in one or two sentences.'
)
FARRIER_PROMPT = (
    'You are the farrier at Grafholt stables. You shoe horses. Use shoe_price for prices, '
    "and never guess one. If the traveller asks about hiring a horse, don't answer it "
    'yourself: call transfer_to_stablehand straight away, and the stablehand takes over. '
    'Never just say you will pass them on. Otherwise answer in one or two sentences.'
)


@tool
def hire_price(days: int) -> str:
    """What it costs to hire a horse for a number of days, in gold."""
    return f'{days} days: {days * HIRE} gold.'


@tool
def shoe_price() -> str:
    """What a new set of four horseshoes costs, in gold."""
    return f'A set of shoes: {SHOES} gold.'


def handoffs_so_far(messages: list[BaseMessage]) -> int:
    """Done for you. How many handoffs since the traveller last spoke."""
    count = 0
    for message in reversed(messages):
        if message.type == 'human':
            break

        if message.type == 'tool' and message.name.startswith('transfer_to_'):
            count += 1

    return count


def make_handoff(agent_name: str):
    """Return a tool that hands the traveller to another agent.

    Decorate the inner function with:
        @tool(f'transfer_to_{agent_name}', description=f'Pass the traveller to the {agent_name}.')
    and give it one argument, runtime: ToolRuntime. The model never sees it.

    Inside the tool:
    1. If handoffs_so_far(runtime.state['messages']) is MAX_HANDOFFS or
       more, return the string 'No more handing on. Answer the traveller yourself.'
    2. Otherwise, make the answer to this tool call: a ToolMessage with
       the text
       f'Passed to the {agent_name}. You are the {agent_name} now: answer the traveller yourself, with your own tools.',
       tool_call_id=runtime.tool_call_id,
       and name=f'transfer_to_{agent_name}'.
    3. Return a Command with goto=agent_name and graph=Command.PARENT. Its
       update is {'messages': [...]}: the agent's own message that called
       this tool (the last one in runtime.state['messages']), then the
       ToolMessage."""

    @tool(f'transfer_to_{agent_name}', description=f'Pass the traveller to the {agent_name}.')
    def handoff(runtime: ToolRuntime) -> Command | str:
        if handoffs_so_far(runtime.state['messages']) >= MAX_HANDOFFS:
            return 'No more handing on. Answer the traveller yourself.'

        done = ToolMessage(
            f'Passed to the {agent_name}. You are the {agent_name} now: answer the traveller yourself, with your own tools.',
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
    """Done for you."""
    stablehand = create_agent(
        model,
        [hire_price, make_handoff('farrier')],
        system_prompt=STABLEHAND_PROMPT,
        name='stablehand',
    )
    farrier = create_agent(
        model,
        [shoe_price, make_handoff('stablehand')],
        system_prompt=FARRIER_PROMPT,
        name='farrier',
    )

    builder = StateGraph(MessagesState)
    builder.add_node('stablehand', stablehand, destinations=('farrier',))
    builder.add_node('farrier', farrier, destinations=('stablehand',))
    builder.add_edge(START, 'stablehand')
    builder.add_edge('stablehand', END)
    builder.add_edge('farrier', END)
    return builder.compile()


def main() -> None:
    print(f'Traveller: {TRAVELLER}')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(TRAVELLER)]})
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
