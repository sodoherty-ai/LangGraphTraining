"""Day 4 demo: when a tool goes wrong.

Run it from this day's folder. It uses fake models, so it doesn't need .env:
    uv run demos/tool_errors.py

The numbered comments match the lesson.
"""

from langchain.tools import tool
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition


class FakeToolModel(GenericFakeChatModel):
    """GenericFakeChatModel can't bind tools. This one can: its replies are
    already written, so there's nothing to do."""

    def bind_tools(self, tools, **kwargs):
        return self


def asks_for(name: str, **args) -> AIMessage:
    """A reply that calls one tool, the way a real model's would."""
    return AIMessage(content='', tool_calls=[{'name': name, 'args': args, 'id': f'call_{name}'}])


@tool
def light_lamp(street: str, hour: int) -> str:
    """Light the lamp on one street. hour is the hour, from 0 to 23."""
    return f'The lamp on {street} is lit at {hour}:00.'


@tool
def ring_bell(times: int) -> str:
    """Ring the town bell."""
    return 'Dong! ' * (100 // times)  # a bug: times=0 divides by zero


def build_graph(model, **tool_node_options) -> CompiledStateGraph:
    tools = [light_lamp, ring_bell]

    def agent(state: MessagesState) -> dict:
        return {'messages': [model.bind_tools(tools).invoke(state['messages'])]}

    builder = StateGraph(MessagesState)
    builder.add_node(agent)
    builder.add_node('tools', ToolNode(tools, **tool_node_options))
    builder.add_edge(START, 'agent')
    builder.add_conditional_edges('agent', tools_condition)
    builder.add_edge('tools', 'agent')
    return builder.compile()


if __name__ == '__main__':
    # 1. Bad arguments. The model sends 'dusk' where a number should be.
    #    ToolNode doesn't crash: it sends the error back as a ToolMessage,
    #    and the model gets a chance to try again.
    model = FakeToolModel(
        messages=iter(
            [
                asks_for('light_lamp', street='Mill Lane', hour='dusk'),
                asks_for('light_lamp', street='Mill Lane', hour=19),
                'The lamp is lit.',
            ]
        )
    )
    result = build_graph(model).invoke({'messages': [HumanMessage('Light Mill Lane at dusk')]})
    for message in result['messages']:
        if message.type == 'tool':
            print('Section 1:', message.text.splitlines()[0])

    # 2. A bug in a tool. By default the error is raised, and the run stops,
    #    so you find out and fix it.
    model = FakeToolModel(messages=iter([asks_for('ring_bell', times=0), 'Done.']))
    try:
        build_graph(model).invoke({'messages': [HumanMessage('Ring the bell')]})
    except ZeroDivisionError as error:
        print('Section 2: the run stopped with', type(error).__name__, error)

    # 3. handle_tool_errors=True sends every error back to the model as a
    #    message instead. The run carries on, but a bug can hide in there.
    model = FakeToolModel(messages=iter([asks_for('ring_bell', times=0), 'The bell is stuck.']))
    graph = build_graph(model, handle_tool_errors=True)
    result = graph.invoke({'messages': [HumanMessage('Ring the bell')]})
    print('Section 3:', result['messages'][2].text.splitlines()[0])
