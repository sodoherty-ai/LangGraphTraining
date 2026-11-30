"""Day 4, exercise 1: the gossip with a short memory.

The village gossip chats all day, but only ever remembers the last few
things said. The whole conversation is kept on the thread. The gossip's
model is only ever sent the end of it.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, trim_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

MAX_TURNS = 6
MAX_MESSAGES = 5  # the most the model is sent, with the system prompt
GOSSIP_PROMPT = (
    'You are the village gossip of Lanternfell. Chat in one or two short sentences, '
    'and always have a rumour to share.'
)


@dataclass
class Context:
    model: BaseChatModel


def recent(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Return the end of the conversation, for the model.

    Put SystemMessage(GOSSIP_PROMPT) in front of the messages, then trim
    them with trim_messages(): at most MAX_MESSAGES messages, counting
    each message as one (token_counter=len), keeping the last ones
    (strategy='last'), keeping the system prompt (include_system=True),
    and starting on a question (start_on='human')."""
    return trim_messages(
        [SystemMessage(GOSSIP_PROMPT)] + messages,
        max_tokens=MAX_MESSAGES,
        token_counter=len,
        strategy='last',
        include_system=True,
        start_on='human',
    )


def chat(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """A node. Invoke runtime.context.model with recent(state['messages']),
    and return the reply in the messages key."""
    answer = runtime.context.model.invoke(recent(state['messages']))
    return {'messages': [answer]}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> chat -> END, with a checkpointer."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(chat)
    builder.add_edge(START, 'chat')
    builder.add_edge('chat', END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph()
    config = {'configurable': {'thread_id': 'gossip'}}
    context = Context(model=get_model())
    print('Chat with the gossip. Tell them your name first, then keep talking,')
    print('and after a few turns ask if they remember it. Press Enter on an empty line to leave.\n')
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break

        result = graph.invoke({'messages': [HumanMessage(said)]}, config, context=context)
        print(f'Gossip: {result["messages"][-1].text}')
        print(f'  (the thread holds {len(result["messages"])} messages)\n')


if __name__ == '__main__':
    main()
