"""Day 2 demo: add_messages, the reducer every chat agent uses.

Run it from this day's folder:
    uv run demos/messages_preview.py

There's no LLM here. The 'bot' node is ordinary Python that pretends
to be one. Week 4 swaps it for a real model.
"""

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.message import add_messages


# 1. MessagesState is a ready-made state with one key, 'messages', whose
#    reducer is add_messages. A node returns only its NEW messages.
def bot(state: MessagesState) -> dict:
    last_message = state['messages'][-1]
    return {'messages': [AIMessage(f'Hello, {last_message.content}!')]}


def build_graph():
    builder = StateGraph(MessagesState)
    builder.add_node(bot)
    builder.add_edge(START, 'bot')
    builder.add_edge('bot', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()

    # 2. You can pass plain (role, text) pairs. add_messages turns them into
    #    message objects and gives each one an id.
    result = graph.invoke({'messages': [('user', 'Ada')]})
    for message in result['messages']:
        print(f'{type(message).__name__}: {message.content!r}')

    # 3. A conversation is the old messages plus a new one. Pass them all
    #    back in, and the bot answers the newest.
    conversation = result['messages'] + [('user', 'Ada again')]
    result = graph.invoke({'messages': conversation})
    print('Messages now:', len(result['messages']))
    print('Last reply:', result['messages'][-1].content)

    # 4. add_messages is an ordinary function, so you can call it yourself.
    #    A message with the SAME id as an existing one replaces it instead
    #    of being added. That's how you edit a message.
    first_id = result['messages'][0].id
    edited = add_messages(result['messages'], [AIMessage('(edited)', id=first_id)])
    print('After the edit:', len(edited), 'messages, and the first is', repr(edited[0].content))
