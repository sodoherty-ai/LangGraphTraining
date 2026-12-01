"""Day 3, exercise 2: the postmaster.

The postmaster of Grafholt, a model with three tools, weighs parcels,
prices them and sends them. Sending costs the customer money, so it
must only happen when they ask for it, never when they only ask the
price. Write the evaluators that check her trajectory: the tools she
called, in order.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_postmaster.py
"""

from dataclasses import dataclass
from typing import Literal

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from grafholt.evals import evaluate, print_report
from grafholt.llm import get_model

POSTMASTER_PROMPT = (
    'You are the postmaster of Grafholt. To price a parcel, call weigh, then price. Only '
    'call send if the customer asks you to send it. Then answer in one short sentence.'
)
DATASET = [
    {
        'inputs': {'request': 'Please send this parcel of apples to Ashby.'},
        'reference_outputs': {'tools': ['weigh', 'price', 'send']},
    },
    {
        'inputs': {'request': 'How much would it cost to send this sack of flour to Ashby?'},
        'reference_outputs': {'tools': ['weigh', 'price']},
    },
    {
        'inputs': {'request': 'Send my letter to the mill, please.'},
        'reference_outputs': {'tools': ['weigh', 'price', 'send']},
    },
]


def tools_called(messages: list[BaseMessage]) -> list[str]:
    """The trajectory: the name of every tool the model asked for, in
    order. For each message that is an AIMessage (use isinstance), add
    the 'name' of each call in its .tool_calls to the list."""
    names = []
    for message in messages:
        if isinstance(message, AIMessage):
            names += [call['name'] for call in message.tool_calls]

    return names


def follows_the_steps(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Did she take every step in reference_outputs['tools'], in that
    order? Other calls in between are allowed: a second weigh doesn't
    matter. Go through outputs['tools'] once, keeping a count of how
    many reference steps you've matched so far:

        matched = 0
        for name in called:
            if matched < len(steps) and name == steps[matched]:
                matched += 1

    The score is True when matched == len(steps). The comment is
    f'called {called}'.

    Return {'key': 'follows_the_steps', 'score': ..., 'comment': ...}."""
    steps = reference_outputs['tools']
    called = outputs['tools']
    matched = 0
    for name in called:
        if matched < len(steps) and name == steps[matched]:
            matched += 1

    score = matched == len(steps)
    return {'key': 'follows_the_steps', 'score': score, 'comment': f'called {called}'}


def no_extra_tools(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Did she call only tools in reference_outputs['tools']? The extras
    are the names in outputs['tools'] that aren't in the reference, in
    the order called. The score is True when there are none. The
    comment is f'extra: {extras}'.

    Return {'key': 'no_extra_tools', 'score': ..., 'comment': ...}."""
    extras = [name for name in outputs['tools'] if name not in reference_outputs['tools']]
    return {'key': 'no_extra_tools', 'score': not extras, 'comment': f'extra: {extras}'}


@tool
def weigh(parcel: str) -> str:
    """Weigh a parcel. parcel says what it is, like 'a sack of flour'."""
    return '3 pounds'


@tool
def price(pounds: int) -> str:
    """The price to send a parcel. pounds is its weight in pounds."""
    return f'{pounds * 2} copper pieces'


@tool
def send(parcel: str, place: str) -> str:
    """Send a parcel and charge the customer. parcel says what it is, and
    place is where it goes."""
    return f'{parcel} sent to {place}'


TOOLS = [weigh, price, send]


@dataclass
class Context:
    model: BaseChatModel


def postmaster(state: MessagesState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(POSTMASTER_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def route_after_postmaster(state: MessagesState) -> Literal['tools', '__end__']:
    if state['messages'][-1].tool_calls:
        return 'tools'

    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(postmaster)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'postmaster')
    builder.add_conditional_edges('postmaster', route_after_postmaster)
    builder.add_edge('tools', 'postmaster')
    return builder.compile()


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())

    def target(inputs: dict) -> dict:
        result = graph.invoke({'messages': [HumanMessage(inputs['request'])]}, context=context)
        return {'tools': tools_called(result['messages']), 'answer': result['messages'][-1].text}

    print_report(evaluate(target, DATASET, [follows_the_steps, no_extra_tools]))


if __name__ == '__main__':
    main()
