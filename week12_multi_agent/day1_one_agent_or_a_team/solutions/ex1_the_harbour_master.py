"""Day 1, exercise 1: the harbour master. (Reference solution)

Ships ask the harbour at Saltmere about tides and berths. The harbour
master is a supervisor: she never answers herself, she only chooses who
acts next. The tide keeper knows the tides, and the berth clerk knows
the fees. Both are agents, and both report back to her.

    START -> harbour_master -> (route_from_harbour_master) -> tide_keeper -> harbour_master
                                                           -> berth_clerk -> harbour_master
                                                           -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it, after setting up .env:
    uv run exercises/ex1_the_harbour_master.py
"""

from typing import Literal

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from grafholt.llm import get_model

QUESTION = 'When is high tide tomorrow, and what does a berth for a large ship cost?'
TIDES = {'today': '6 in the morning', 'tomorrow': '7 in the morning'}
FEES = {'small': 2, 'medium': 5, 'large': 9}
MAX_ROUNDS = 4

MASTER_PROMPT = (
    'You are the harbour master of Saltmere. You never answer ships yourself. Read the '
    'conversation, and choose who acts next: the tide_keeper for tides, the berth_clerk '
    'for berth fees, or done when both have answered.'
    " A worker who has answered has done their part, so don't choose them again."
)
TIDE_PROMPT = (
    'You are the tide keeper. Use tide, and answer only the part about tides, in one '
    'sentence. Say nothing about anything else: someone else answers that.'
)
BERTH_PROMPT = (
    'You are the berth clerk. Use berth_fee with the ship size from the conversation, and '
    'answer only the part about berths, in one sentence. Say nothing about anything else.'
)


@tool
def tide(day: str) -> str:
    """When high tide is, today or tomorrow."""
    time = TIDES.get(day.strip().lower())
    return f'High tide {day} is at {time}.' if time else 'The tide tables stop at tomorrow.'


@tool
def berth_fee(size: str) -> str:
    """What a berth costs for a night, for a small, medium or large ship."""
    gold = FEES.get(size.strip().lower())
    return (
        f'A berth for a {size} ship costs {gold} gold a night.'
        if gold
        else 'Sizes are small, medium or large.'
    )


def who_answered(messages: list[BaseMessage]) -> str:
    """Done for you. The names of everyone who has answered so far, like 'cook, baker'."""
    names = []
    for message in messages:
        if message.type == 'ai' and message.text and message.name not in names:
            names.append(message.name)

    return ', '.join(names) or 'nobody yet'


class HarbourState(MessagesState):
    next: str
    rounds: int


class Choice(BaseModel):
    next: Literal['tide_keeper', 'berth_clerk', 'done'] = Field(
        description='Who acts next, or done if the question is fully answered.'
    )


def make_harbour_master(model: BaseChatModel):
    """Done for you. The supervisor node, as in the guild hall."""
    chooser = model.with_structured_output(Choice, include_raw=True)

    def harbour_master(state: HarbourState) -> dict:
        prompt = [
            SystemMessage(MASTER_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        choice = chooser.invoke(prompt)['parsed']
        next_worker = choice.next if choice else 'done'
        print(f'  harbour master: {next_worker}')

        update = {'next': next_worker, 'rounds': state.get('rounds', 0) + 1}
        if next_worker != 'done':
            update['messages'] = [
                HumanMessage(f'Over to you, {next_worker}.', name='harbour_master')
            ]

        return update

    return harbour_master


def route_from_harbour_master(
    state: HarbourState,
) -> Literal['tide_keeper', 'berth_clerk', '__end__']:
    """A router. Return END when the harbour master chose 'done', or when
    she has had MAX_ROUNDS rounds already (state['rounds']), so the team
    can never loop forever. Otherwise return who she chose, state['next']."""
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    """Build and compile the harbour, with HarbourState:

    1. Make the two workers with create_agent(): the tide keeper, with
       the tide tool, system_prompt=TIDE_PROMPT and name='tide_keeper';
       the berth clerk, with berth_fee, BERTH_PROMPT and name='berth_clerk'.
    2. Add three nodes: 'harbour_master', from make_harbour_master(model),
       and the two agents, named 'tide_keeper' and 'berth_clerk'.
    3. Edges: START to harbour_master. Conditional edges from
       harbour_master, with route_from_harbour_master. And an edge from
       each worker back to harbour_master, so she chooses again."""
    tide_keeper = create_agent(model, [tide], system_prompt=TIDE_PROMPT, name='tide_keeper')
    berth_clerk = create_agent(model, [berth_fee], system_prompt=BERTH_PROMPT, name='berth_clerk')

    builder = StateGraph(HarbourState)
    builder.add_node('harbour_master', make_harbour_master(model))
    builder.add_node('tide_keeper', tide_keeper)
    builder.add_node('berth_clerk', berth_clerk)

    builder.add_edge(START, 'harbour_master')
    builder.add_conditional_edges('harbour_master', route_from_harbour_master)
    builder.add_edge('tide_keeper', 'harbour_master')
    builder.add_edge('berth_clerk', 'harbour_master')
    return builder.compile()


def main() -> None:
    print(f'A ship asks: {QUESTION}')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(QUESTION)]})
    for message in result['messages']:
        if message.type == 'ai' and message.text:
            print(f'  {message.name}: {message.text}')


if __name__ == '__main__':
    main()
