"""Day 2, exercise 3: an echo bot. (Reference solution)

Your first chat graph, with no LLM yet. It uses MessagesState, so its one
key, 'messages', has the add_messages reducer.

Check your work, from this day's folder:
    uv run pytest -k ex3
"""

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph


def echo(state: MessagesState) -> dict:
    """Reply to the newest message with an AIMessage whose text is
    'You said: ' followed by the newest message's text.

        messages in:  [HumanMessage('hello')]
        you return:   {'messages': [AIMessage('You said: hello')]}

    The newest message is state['messages'][-1], and its text is .content.
    Return ONLY the new message. add_messages adds it to the others.
    """
    newest = state['messages'][-1]
    return {'messages': [AIMessage(f'You said: {newest.content}')]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState)
    builder.add_node(echo)
    builder.add_edge(START, 'echo')
    builder.add_edge('echo', END)
    return builder.compile()


if __name__ == '__main__':
    result = build_graph().invoke({'messages': [('user', 'hello')]})
    for message in result['messages']:
        print(f'{type(message).__name__}: {message.content!r}')
