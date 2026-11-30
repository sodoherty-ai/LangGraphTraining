"""Day 2 demo: a model inside a node.

Run it from this day's folder:
    uv run demos/tavern_rumour.py

A one-node graph asks the model for a rumour about a town. The numbered
comments match the lesson.
"""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

# 1. The prompt is a template. The node fills in the gaps from the state.
RUMOUR_PROMPT = (
    'You are a gossip in a fantasy tavern. Tell one rumour about the town of '
    '{town}, in one sentence. The mood in town is {mood}.'
)


class RumourState(TypedDict, total=False):
    town: str
    mood: str
    rumour: str


# 2. The context: things a node needs that aren't part of the state. The
#    model goes here, so the graph can run with a real one or a fake one.
@dataclass
class Context:
    model: BaseChatModel


# 3. A node that wants the context takes a second argument, runtime.
#    runtime.context is the Context passed to invoke().
def hear_rumour(state: RumourState, runtime: Runtime[Context]) -> dict:
    prompt = RUMOUR_PROMPT.format(town=state['town'], mood=state['mood'])
    reply = runtime.context.model.invoke(prompt)
    return {'rumour': reply.text}


# 4. context_schema tells the graph what kind of context to expect.
def build_graph() -> CompiledStateGraph:
    builder = StateGraph(RumourState, context_schema=Context)
    builder.add_node(hear_rumour)
    builder.add_edge(START, 'hear_rumour')
    builder.add_edge('hear_rumour', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    context = Context(model=get_model())

    # 5. Pass the context to invoke(), next to the state.
    print(graph.invoke({'town': 'Lanternfell', 'mood': 'nervous'}, context=context))
    print(graph.invoke({'town': 'Lanternfell', 'mood': 'cheerful'}, context=context))
