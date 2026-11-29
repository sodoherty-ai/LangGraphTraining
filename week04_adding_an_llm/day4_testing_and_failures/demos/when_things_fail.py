"""Day 4 demo: when a model call fails.

Run it from this day's folder:
    uv run demos/when_things_fail.py

No .env needed. Fake models play the part of a model having a bad day.
The numbered comments match the lesson.
"""

from dataclasses import dataclass
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy
from pydantic import BaseModel


class FlakyModel(GenericFakeChatModel):
    """A pretend model whose first two calls fail, like a busy server."""

    failures_left: int = 2

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        if self.failures_left > 0:
            self.failures_left -= 1
            print('  ...the call failed')
            raise ConnectionError('The server is busy')

        return super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)


class ToolFakeModel(GenericFakeChatModel):
    """A pretend model that supports structured output. (Day 4's lesson explains.)"""

    def bind_tools(self, tools, **kwargs):
        return self


class Weather(BaseModel):
    sky: Literal['sunny', 'rainy', 'stormy']


class TownState(TypedDict, total=False):
    question: str
    answer: str
    weather: str


@dataclass
class Context:
    model: BaseChatModel


def ask(state: TownState, runtime: Runtime[Context]) -> dict:
    return {'answer': runtime.context.model.invoke(state['question']).text}


# 2. include_raw=True: instead of raising an error on a bad reply, it
#    returns a dict. 'parsed' is the object, or None if it went wrong.
def read_weather(state: TownState, runtime: Runtime[Context]) -> dict:
    reader = runtime.context.model.with_structured_output(Weather, include_raw=True)
    result = reader.invoke(state['question'])
    if result['parsed'] is None:
        return {'weather': 'unknown'}

    return {'weather': result['parsed'].sky}


def build_ask_graph() -> CompiledStateGraph:
    builder = StateGraph(TownState, context_schema=Context)

    # 1. A retry policy: if the node raises an error, run it again, up to
    #    3 attempts in all, waiting a little longer each time.
    builder.add_node(ask, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1))
    builder.add_edge(START, 'ask')
    builder.add_edge('ask', END)
    return builder.compile()


def build_weather_graph() -> CompiledStateGraph:
    builder = StateGraph(TownState, context_schema=Context)
    builder.add_node(read_weather)
    builder.add_edge(START, 'read_weather')
    builder.add_edge('read_weather', END)
    return builder.compile()


if __name__ == '__main__':
    # Section 1: two failures, then success, thanks to the retry policy.
    print('Section 1: asking a flaky model')
    flaky = FlakyModel(messages=iter(['Bright and clear.']))
    result = build_ask_graph().invoke({'question': 'Weather?'}, context=Context(model=flaky))
    print('Section 1:', result['answer'])

    # Section 2: a good reply, then a reply that's text instead of the
    # structured output we asked for.
    graph = build_weather_graph()
    good = AIMessage('', tool_calls=[{'name': 'Weather', 'args': {'sky': 'rainy'}, 'id': '1'}])
    for reply in [good, AIMessage('It looks a bit grey, honestly.')]:
        model = ToolFakeModel(messages=iter([reply]))
        result = graph.invoke({'question': 'Weather?'}, context=Context(model=model))
        print('Section 2:', result['weather'])
