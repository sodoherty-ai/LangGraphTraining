"""Day 4 demo: stepping through an agent with a breakpoint.

Run it from this day's folder, after setting up .env:
    uv run demos/step_through.py

A breakpoint pauses the agent before every tool call, without changing
the tools at all, so you can see what it's about to do. It's for
debugging, not for asking players. The numbered comments match the
lesson.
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
    'You are the quartermaster of Lanternfell. Use count_stock to answer questions '
    'about the store, one item at a time. Answer in one short sentence.'
)
STOCK = {'arrows': 120, 'rope': 6, 'torches': 0}


@tool
def count_stock(item: str) -> str:
    """Count how many of one item are in the store, like arrows or rope."""
    return f'{STOCK.get(item, 0)} {item} in the store.'


def build_agent(model: BaseChatModel, checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    # 1. interrupt_before stops the run before the named nodes, every time.
    #    create_agent's nodes are called 'model' and 'tools'.
    return create_agent(
        model,
        [count_stock],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
        interrupt_before=['tools'],
    )


if __name__ == '__main__':
    agent = build_agent(get_model(), InMemorySaver())
    config = {'configurable': {'thread_id': 'stocktake'}}
    question = 'Do we have more arrows than rope? And any torches?'
    print('You:', question)

    # 2. The run stops before the tools node. There's no question to answer.
    agent.invoke({'messages': [HumanMessage(question)]}, config)
    snapshot = agent.get_state(config)
    while snapshot.next:
        # 3. While it's paused, read what it's about to do from the state.
        calls = snapshot.values['messages'][-1].tool_calls
        waiting = [(call['name'], call['args']) for call in calls]
        print('Paused before', snapshot.next, 'with', waiting)
        input('Press Enter to let it run... ')
        # 4. invoke(None, config) carries on from the pause, as in week 6.
        agent.invoke(None, config)
        snapshot = agent.get_state(config)

    print('Quartermaster:', snapshot.values['messages'][-1].text)
