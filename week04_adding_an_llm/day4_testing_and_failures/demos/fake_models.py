"""Day 4 demo: fake chat models.

Run it from this day's folder:
    uv run demos/fake_models.py

No .env needed. Nothing here calls a real model. The numbered comments
match the lesson.
"""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime


class GreetingState(TypedDict, total=False):
    name: str
    greeting: str


@dataclass
class Context:
    model: BaseChatModel


def greet(state: GreetingState, runtime: Runtime[Context]) -> dict:
    reply = runtime.context.model.invoke(f'Greet {state['name']} in one short sentence.')
    return {'greeting': reply.text}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(GreetingState, context_schema=Context)
    builder.add_node(greet)
    builder.add_edge(START, 'greet')
    builder.add_edge('greet', END)
    return builder.compile()


if __name__ == '__main__':
    # 1. A fake model gives the replies you list, in order. iter() turns
    #    the list into something it can take one reply at a time from.
    model = GenericFakeChatModel(messages=iter(['Hello, Mara!', 'Well met, Tam.']))
    print('Section 1:', model.invoke('Say hello').text)
    print('Section 1:', model.invoke('Whatever you send, the reply is fixed').text)

    # 2. It has the same methods as a real model, so a graph can't tell the
    #    difference. The result is the same every time, and it's free.
    graph = build_graph()
    fake = GenericFakeChatModel(messages=iter(['Greetings, Bram!']))
    print('Section 2:', graph.invoke({'name': 'Bram'}, context=Context(model=fake)))

    # 3. When it runs out of replies, it raises an error.
    try:
        model.invoke('One more?')
    except StopIteration:
        print('Section 3: StopIteration, the fake has no replies left')

    # 4. The plain fake can't do structured output. The course's fake_model
    #    fixture adds that, along with a few other extras.
    try:
        fake.with_structured_output(GreetingState)
    except NotImplementedError as error:
        print('Section 4:', error)
