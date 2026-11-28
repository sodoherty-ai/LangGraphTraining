"""Run an agent graph and print each step as it happens.

Week 5 introduces it. The demos and exercises use it, so you see every
tool call and result the moment it's ready, instead of waiting for the
whole run to finish:

    from hollowmere.show import run_and_show

    result = run_and_show(graph, {'messages': [HumanMessage(question)]}, name='Esk')

It's built on stream(stream_mode='values') from week 1, day 3: the whole
state after every step. Each step, it prints the messages it hasn't
printed yet. Week 9 goes further, and streams the model's words as it
writes them.
"""

from langchain_core.messages import BaseMessage
from langgraph.graph.state import CompiledStateGraph


def describe(message: BaseMessage, name: str = 'Agent') -> str:
    """One line for a message, with a label saying who it's from."""
    if message.type == 'human':
        label, text = 'You', message.text
    elif message.type == 'tool':
        label, text = 'Tool says', message.text
    elif message.tool_calls:
        calls = [(call['name'], call['args']) for call in message.tool_calls]
        label, text = f'{name} asks', str(calls)
    else:
        label, text = name, message.text
    width = max(len(name) + 6, len('Tool says:'))
    return f'{label + ":":<{width}} {text}'


def run_and_show(graph: CompiledStateGraph, inputs, name: str = 'Agent', **options) -> dict:
    """Run the graph like invoke(), printing each new message as soon as it
    arrives. Returns the final state, just as invoke() would. Any options,
    like context=..., are passed on to the graph.

    From week 7, inputs can also be a Command(resume=...). Then the first
    state is the saved one, and its messages were already shown, so they
    aren't printed again."""
    resuming = not isinstance(inputs, dict)
    shown = 0
    state = inputs
    for state in graph.stream(inputs, stream_mode='values', **options):
        if resuming:
            # The saved state comes first. Its messages were shown last time.
            shown, resuming = len(state['messages']), False
        for message in state['messages'][shown:]:
            print(describe(message, name))
        shown = len(state['messages'])
    return state
