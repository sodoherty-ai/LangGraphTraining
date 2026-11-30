"""Day 2, exercise 2: the oracle. (Reference solution)

A chat graph where the model plays a mysterious oracle.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

ORACLE_PROMPT = 'You are the Oracle of Lanternfell. Answer in one mysterious sentence.'


@dataclass
class Context:
    model: BaseChatModel


def oracle(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Answer the conversation so far, as the oracle.

    1. Put SystemMessage(ORACLE_PROMPT) in front of state['messages']
    2. Invoke the model with that list
    3. Return the reply in the messages key, as a one-item list

    The system prompt is only for the call. Don't return it.
    """
    messages = [SystemMessage(ORACLE_PROMPT)] + state['messages']
    reply = runtime.context.model.invoke(messages)
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    """Build the graph: START -> oracle -> END, with context_schema=Context."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(oracle)
    builder.add_edge(START, 'oracle')
    builder.add_edge('oracle', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    context = Context(model=get_model())
    messages = []
    print('Ask the oracle. Type quit to stop.')
    while (question := input('> ').strip()) != 'quit':
        result = graph.invoke({'messages': messages + [HumanMessage(question)]}, context=context)
        messages = result['messages']
        print('Oracle:', messages[-1].text)
