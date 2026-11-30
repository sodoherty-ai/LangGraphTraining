"""Day 4 demo: the castle.

Run it from this day's folder, after setting up .env:
    uv run demos/the_castle.py

The lord of Grafholt castle wants a feast. The steward, a supervisor,
hands the work to two teams. The kitchen is a team of its own, with a
head cook, a supervisor, over a cook and a baker. The musicians are one
agent. Each team gets a short brief, works in private, and sends back
only its report. The numbered comments match the lesson.
"""

from typing import Literal

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from grafholt.llm import get_model

REQUEST = 'Prepare a feast for twelve guests tomorrow night, with music.'
MAX_ROUNDS = 4

STEWARD_PROMPT = (
    'You are the steward of Grafholt castle. You never do the work yourself. Read the '
    'conversation, and choose who acts next: the kitchen, which roasts meat and bakes '
    "bread for a number of guests, or the musicians, who book the castle's players for a "
    'night. Choose done once both have reported. Give the team you choose a short task '
    'that it can do, in one sentence that says how many guests.'
    " A team that has reported has done its part, so don't choose it again."
)
HEAD_COOK_PROMPT = (
    'You are the head cook. You never cook yourself. Choose who acts next: the cook for '
    'meat, the baker for bread, or done when the meal is planned.'
    " A worker who has answered has done their part, so don't choose them again."
)
COOK_PROMPT = (
    'You are the cook. You roast meat, and never speak about bread. Call meat_for with the '
    'number of guests, then say what it told you, in one sentence.'
)
BAKER_PROMPT = (
    'You are the baker. You bake bread, and never speak about meat. Call bread_for with the '
    'number of guests, then say what it told you, in one sentence.'
)
MUSICIANS_PROMPT = (
    'You lead the castle musicians. Call book_players, then say what it told you, in one sentence.'
)


@tool
def meat_for(guests: int) -> str:
    """How much meat to roast for a number of guests."""
    return f'{(guests + 3) // 4} hams for {guests} guests.'


@tool
def bread_for(guests: int) -> str:
    """How much bread to bake for a number of guests."""
    return f'{guests * 2} rolls for {guests} guests.'


@tool
def book_players(night: str) -> str:
    """Book the castle's players for a night."""
    return f'The lute, the drum and the fiddle are booked for {night}.'


# ---------- The kitchen: a team of its own ----------


# 1. The kitchen's state is private: the steward never sees these messages.
class KitchenState(MessagesState):
    next: str
    rounds: int


def who_answered(messages: list[BaseMessage]) -> str:
    """The names of everyone who has answered so far, like 'cook, baker'."""
    names = []
    for message in messages:
        if message.type == 'ai' and message.text and message.name not in names:
            names.append(message.name)

    return ', '.join(names) or 'nobody yet'


class KitchenChoice(BaseModel):
    next: Literal['cook', 'baker', 'done'] = Field(description='Who acts next, or done.')


def make_head_cook(model: BaseChatModel):
    chooser = model.with_structured_output(KitchenChoice, include_raw=True)

    def head_cook(state: KitchenState) -> dict:
        prompt = [
            SystemMessage(HEAD_COOK_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        choice = chooser.invoke(prompt)['parsed']
        next_worker = choice.next if choice else 'done'
        print(f'    head cook: {next_worker}')

        update = {'next': next_worker, 'rounds': state.get('rounds', 0) + 1}
        if next_worker != 'done':
            update['messages'] = [HumanMessage(f'Over to you, {next_worker}.', name='head_cook')]

        return update

    return head_cook


def route_from_head_cook(state: KitchenState) -> Literal['cook', 'baker', '__end__']:
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


def build_kitchen(model: BaseChatModel) -> CompiledStateGraph:
    builder = StateGraph(KitchenState)
    builder.add_node('head_cook', make_head_cook(model))
    builder.add_node(
        'cook', create_agent(model, [meat_for], system_prompt=COOK_PROMPT, name='cook')
    )
    builder.add_node(
        'baker', create_agent(model, [bread_for], system_prompt=BAKER_PROMPT, name='baker')
    )
    builder.add_edge(START, 'head_cook')
    builder.add_conditional_edges('head_cook', route_from_head_cook)
    builder.add_edge('cook', 'head_cook')
    builder.add_edge('baker', 'head_cook')
    return builder.compile()


# ---------- The castle: the steward over two teams ----------


class CastleState(MessagesState):
    next: str
    task: str
    rounds: int


# 2. The steward chooses a team, and writes it a brief.
class Choice(BaseModel):
    next: Literal['kitchen', 'musicians', 'done'] = Field(description='Who acts next, or done.')
    task: str = Field(description='A one-sentence task for that team, or empty if done.')


def make_steward(model: BaseChatModel):
    chooser = model.with_structured_output(Choice, include_raw=True)

    def steward(state: CastleState) -> dict:
        prompt = [
            SystemMessage(STEWARD_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        choice = chooser.invoke(prompt)['parsed'] or Choice(next='done', task='')
        if choice.next == 'done':
            print('steward: done')
        else:
            print(f'steward: {choice.next}, with the task: {choice.task}')

        return {'next': choice.next, 'task': choice.task, 'rounds': state.get('rounds', 0) + 1}

    return steward


def route_from_steward(state: CastleState) -> Literal['kitchen', 'musicians', '__end__']:
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


def report(messages: list) -> str:
    """A team's report: everything its agents said, without their tool calls."""
    return ' '.join(m.text for m in messages if m.type == 'ai' and m.text)


# 3. A team is called from a node that translates, as in week 11.
def make_team_node(team: CompiledStateGraph, name: str):
    def call_team(state: CastleState) -> dict:
        # In: only the brief, not the castle's whole conversation.
        result = team.invoke({'messages': [HumanMessage(state['task'])]})

        # 4. Out: only the report. The team's working stays inside it.
        print(f'  {name}: {len(result["messages"])} messages inside, one report out')
        return {'messages': [AIMessage(report(result['messages']), name=name)]}

    return call_team


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    musicians = create_agent(
        model, [book_players], system_prompt=MUSICIANS_PROMPT, name='musicians'
    )

    # 5. Each team is a node. One is a team of agents, one is a single agent.
    builder = StateGraph(CastleState)
    builder.add_node('steward', make_steward(model))
    builder.add_node('kitchen', make_team_node(build_kitchen(model), 'kitchen'))
    builder.add_node('musicians', make_team_node(musicians, 'musicians'))
    builder.add_edge(START, 'steward')
    builder.add_conditional_edges('steward', route_from_steward)
    builder.add_edge('kitchen', 'steward')
    builder.add_edge('musicians', 'steward')
    return builder.compile()


def main() -> None:
    print(f'The lord: {REQUEST}\n')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(REQUEST)]})

    print(f'\nThe steward saw {len(result["messages"])} messages:')
    for message in result['messages']:
        print(f'  {message.name or "the lord"}: {message.text}')


if __name__ == '__main__':
    main()
