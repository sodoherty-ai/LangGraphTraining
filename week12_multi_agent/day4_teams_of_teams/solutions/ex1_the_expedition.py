"""Day 4, exercise 1: the expedition. (Reference solution)

An expedition sets out for the Watchtower. The leader, a supervisor,
hands the work to two teams: the scouts, who check the route, and the
porters, who pack supplies. Each team gets only a short brief, and
sends back only a report. Write report() and make_team_node(). The
rest is done for you.

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it, after setting up .env:
    uv run exercises/ex1_the_expedition.py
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

REQUEST = 'Get us ready for a three-day trip to the Watchtower.'
MAX_ROUNDS = 4

LEADER_PROMPT = (
    'You lead an expedition from Grafholt. You never do the work yourself. Choose who acts '
    'next: the scouts, who check the road to a place, or the porters, who pack food and '
    'water for a number of days. Once both have reported, always choose done. Give the team '
    'you choose a short task that it can do, in one sentence that names the place or the '
    'number of days.'
    " A team that has reported has done its part, so don't choose it again."
)
SCOUTS_PROMPT = (
    'You lead the scouts. You only check roads. Call scout with the place, then report what '
    'it told you, in one sentence.'
)
PORTERS_PROMPT = (
    'You lead the porters. You only pack supplies. Call pack with the number of days, then '
    'report what it told you, in one sentence.'
)


@tool
def scout(destination: str) -> str:
    """Check the road to a place for danger."""
    return f'The road to {destination} is clear, but the bridge is slippery.'


@tool
def pack(days: int) -> str:
    """Pack food and water for a number of days."""
    return f'Packed {days * 3} meals and {days} waterskins each.'


def who_answered(messages: list[BaseMessage]) -> str:
    """Done for you. The names of everyone who has answered so far, like 'cook, baker'."""
    names = []
    for message in messages:
        if message.type == 'ai' and message.text and message.name not in names:
            names.append(message.name)

    return ', '.join(names) or 'nobody yet'


class ExpeditionState(MessagesState):
    next: str
    task: str
    rounds: int


class Choice(BaseModel):
    next: Literal['scouts', 'porters', 'done'] = Field(description='Who acts next, or done.')
    task: str = Field(description='A one-sentence task for that team, or empty if done.')


def make_leader(model: BaseChatModel):
    """Done for you. The supervisor, who writes each team a brief."""
    chooser = model.with_structured_output(Choice, include_raw=True)

    def leader(state: ExpeditionState) -> dict:
        prompt = [
            SystemMessage(LEADER_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        choice = chooser.invoke(prompt)['parsed'] or Choice(next='done', task='')
        task = '' if choice.next == 'done' else choice.task
        print(f'leader: {choice.next} {task}'.rstrip())
        return {'next': choice.next, 'task': choice.task, 'rounds': state.get('rounds', 0) + 1}

    return leader


def route_from_leader(state: ExpeditionState) -> Literal['scouts', 'porters', '__end__']:
    """Done for you."""
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


def report(messages: list[BaseMessage]) -> str:
    """A team's report: the text of every AI message that has text,
    joined with a space. Tool calls (AI messages with no text) and tool
    results are the team's own working, so leave them out."""
    return ' '.join(message.text for message in messages if message.type == 'ai' and message.text)


def make_team_node(team: CompiledStateGraph, name: str):
    """Return a node that calls a team, and translates in and out.

    Inside it, call_team(state):
    1. In: invoke the team with only the brief, state['task'], as one
       HumanMessage in {'messages': [...]}. Not the whole conversation.
    2. Out: return {'messages': [one AIMessage]}. Its text is
       report(result['messages']), and its name= is the team's name, so
       the leader can tell who reported."""

    def call_team(state: ExpeditionState) -> dict:
        result = team.invoke({'messages': [HumanMessage(state['task'])]})
        return {'messages': [AIMessage(report(result['messages']), name=name)]}

    return call_team


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    """Done for you."""
    scouts = create_agent(model, [scout], system_prompt=SCOUTS_PROMPT, name='scouts')
    porters = create_agent(model, [pack], system_prompt=PORTERS_PROMPT, name='porters')

    builder = StateGraph(ExpeditionState)
    builder.add_node('leader', make_leader(model))
    builder.add_node('scouts', make_team_node(scouts, 'scouts'))
    builder.add_node('porters', make_team_node(porters, 'porters'))
    builder.add_edge(START, 'leader')
    builder.add_conditional_edges('leader', route_from_leader)
    builder.add_edge('scouts', 'leader')
    builder.add_edge('porters', 'leader')
    return builder.compile()


def main() -> None:
    print(f'The request: {REQUEST}')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(REQUEST)]})
    print(f'\nThe leader saw {len(result["messages"])} messages:')
    for message in result['messages'][1:]:
        print(f'  {message.name}: {message.text}')


if __name__ == '__main__':
    main()
