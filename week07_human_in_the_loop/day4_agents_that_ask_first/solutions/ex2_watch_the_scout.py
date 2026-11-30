"""Day 4, exercise 2: watch the scout. (Reference solution)

The scout is an agent that looks around the marsh with its tools. It's
been giving odd answers, so you'll put a breakpoint before its tools and
watch each step it takes.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from lanternfell.llm import get_model

SYSTEM_PROMPT = (
    'You are a scout in the marshes of Lanternfell. Use scout to look in a direction, '
    'one direction at a time. Answer in one short sentence.'
)
SIGHTS = {
    'north': 'a broken bridge',
    'south': 'the road home',
    'east': 'smoke from a camp',
    'west': 'nothing but reeds',
}


@tool
def scout(direction: str) -> str:
    """Look out in one direction: north, south, east or west."""
    return f'To the {direction}: {SIGHTS.get(direction, 'fog')}.'


def build_agent(model: BaseChatModel, checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Make the agent with create_agent(): the model, [scout], the
    SYSTEM_PROMPT, the checkpointer, and a breakpoint before the 'tools'
    node (interrupt_before=['tools'])."""
    return create_agent(
        model,
        [scout],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
        interrupt_before=['tools'],
    )


def waiting_calls(agent: CompiledStateGraph, config: dict) -> list[str]:
    """If the agent is paused before 'tools' (get_state(config).next is
    ('tools',)), return the tool calls it's about to make, from the last
    message's .tool_calls, as strings like 'scout north' (the tool's name,
    then the values of its args, separated by spaces). Otherwise, return []."""
    snapshot = agent.get_state(config)
    if snapshot.next != ('tools',):
        return []

    calls = snapshot.values['messages'][-1].tool_calls
    return [' '.join([call['name'], *map(str, call['args'].values())]) for call in calls]


def step(agent: CompiledStateGraph, config: dict) -> list[str]:
    """Let the paused agent carry on to the next breakpoint, or the end:
    invoke(None, config). Then return waiting_calls() for the new pause."""
    agent.invoke(None, config)
    return waiting_calls(agent, config)


if __name__ == '__main__':
    agent = build_agent(get_model(), InMemorySaver())
    config = {'configurable': {'thread_id': 'patrol'}}
    question = 'Is there anyone camped nearby? Check east and north.'
    print('You:  ', question)
    agent.invoke({'messages': [HumanMessage(question)]}, config)
    calls = waiting_calls(agent, config)
    while calls:
        print('Next: ', calls)
        input('Press Enter to let the scout look... ')
        calls = step(agent, config)
    print('Scout:', agent.get_state(config).values['messages'][-1].text)
