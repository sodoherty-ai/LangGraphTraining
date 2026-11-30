"""Day 2 demo: a chat graph.

Run it from this day's folder:
    uv run demos/chat_graph.py

The numbered comments match the lesson.
"""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

SYSTEM_PROMPT = 'You are a helpful guide to the town of Lanternfell. Keep answers to two sentences.'


@dataclass
class Context:
    model: BaseChatModel


# 1. MessagesState is a ready-made state with one key, messages, which uses
#    the add_messages reducer from week 2. Returning a message adds it.
def chat(state: MessagesState, runtime: Runtime[Context]) -> dict:
    # 2. The system prompt is added here, for the call only. It isn't saved
    #    in the state, so it can't pile up or be changed by the user.
    messages = [SystemMessage(SYSTEM_PROMPT)] + state['messages']
    reply = runtime.context.model.invoke(messages)
    return {'messages': [reply]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(chat)
    builder.add_edge(START, 'chat')
    builder.add_edge('chat', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    context = Context(model=get_model())

    # 3. The graph has no memory between runs yet (that's week 6), so we
    #    keep the messages and pass them back in each time.
    messages = []
    for question in ['What is Lanternfell famous for?', 'Is it safe at night?']:
        result = graph.invoke({'messages': messages + [HumanMessage(question)]}, context=context)
        messages = result['messages']
        print('You:  ', question)
        print('Guide:', messages[-1].text)
    print(f'The state now holds {len(messages)} messages.')
