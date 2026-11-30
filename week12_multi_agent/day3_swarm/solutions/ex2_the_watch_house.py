"""Day 3, exercise 2: the watch house. (Reference solution)

At the watch house by the North Gate, the sergeant takes reports of
trouble, and the captain hands out bounties. Visitors talk over several
turns, and whoever they were last talking to keeps talking. The agents
and their handoff tools are done for you. Write build_graph() and
talk().

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_watch_house.py
"""

from typing import Literal

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from grafholt.llm import get_model

VISITOR_SAYS = [
    'There are wolves on the north road!',
    'Is there a bounty for them?',
    'How do I claim it?',
]
BOUNTIES = {'wolves': 10, 'bandits': 25}

SERGEANT_PROMPT = (
    'You are the sergeant of the watch in Grafholt. Use report to write down trouble. If '
    "the visitor asks about bounties, don't answer it yourself: call transfer_to_captain "
    'straight away, and the captain takes over. Never just say you will pass them on. '
    'Otherwise answer in one or two sentences.'
)
CAPTAIN_PROMPT = (
    'You are the captain of the watch in Grafholt. Use bounty to look up bounties. To claim '
    "one, bring proof to the watch house. If the visitor reports trouble, don't answer it "
    'yourself: call transfer_to_sergeant straight away, and the sergeant takes over. Never '
    'just say you will pass them on. Otherwise answer in one or two sentences.'
)


@tool
def report(trouble: str) -> str:
    """Write down a report of trouble."""
    return f'Reported: {trouble}. A patrol will go out.'


@tool
def bounty(target: str) -> str:
    """The bounty on a kind of trouble, in gold: wolves or bandits."""
    gold = next((gold for name, gold in BOUNTIES.items() if name in target.lower()), None)
    return f'{gold} gold for {target}.' if gold else f'No bounty on {target}.'


class WatchState(MessagesState):
    active: str


def make_handoff(agent_name: str):
    """Done for you. A handoff that makes agent_name the active one."""

    @tool(f'transfer_to_{agent_name}', description=f'Pass the visitor to the {agent_name}.')
    def handoff(runtime: ToolRuntime) -> Command:
        done = ToolMessage(
            f'Passed to the {agent_name}. You are the {agent_name} now: answer the visitor yourself, with your own tools.',
            tool_call_id=runtime.tool_call_id,
            name=f'transfer_to_{agent_name}',
        )
        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={'messages': [runtime.state['messages'][-1], done], 'active': agent_name},
        )

    return handoff


def route_to_active(state: WatchState) -> Literal['sergeant', 'captain']:
    """Done for you. A new visitor meets the sergeant."""
    return state.get('active', 'sergeant')


def build_graph(model: BaseChatModel, checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Build the watch house, with WatchState:

    1. Two agents, made with create_agent(). The sergeant has report and
       make_handoff('captain'), SERGEANT_PROMPT, name='sergeant'. The
       captain has bounty and make_handoff('sergeant'), CAPTAIN_PROMPT,
       name='captain'.
    2. Add each as a node, with destinations= naming the other.
    3. Conditional edges from START, with route_to_active. An edge from
       each agent to END.
    4. Compile with the checkpointer, so the conversation and who's
       active are kept between turns."""
    sergeant = create_agent(
        model,
        [report, make_handoff('captain')],
        system_prompt=SERGEANT_PROMPT,
        name='sergeant',
    )
    captain = create_agent(
        model,
        [bounty, make_handoff('sergeant')],
        system_prompt=CAPTAIN_PROMPT,
        name='captain',
    )

    builder = StateGraph(WatchState)
    builder.add_node('sergeant', sergeant, destinations=('captain',))
    builder.add_node('captain', captain, destinations=('sergeant',))
    builder.add_conditional_edges(START, route_to_active)
    builder.add_edge('sergeant', END)
    builder.add_edge('captain', END)
    return builder.compile(checkpointer=checkpointer)


def talk(graph: CompiledStateGraph, visitor: str, words: str) -> str:
    """One turn. The visitor is the thread: {'configurable': {'thread_id': visitor}}.

    Invoke the graph with only the new words, as a HumanMessage in
    {'messages': [...]}. The rest of the conversation is in the save.
    Return who answered and what they said, from the last message:
    f'{message.name}: {message.text}'."""
    config = {'configurable': {'thread_id': visitor}}
    result = graph.invoke({'messages': [HumanMessage(words)]}, config)
    message = result['messages'][-1]
    return f'{message.name}: {message.text}'


def main() -> None:
    graph = build_graph(get_model(), InMemorySaver())
    for words in VISITOR_SAYS:
        print(f'Visitor: {words}')
        print(f'  {talk(graph, "visitor-1", words)}')


if __name__ == '__main__':
    main()
