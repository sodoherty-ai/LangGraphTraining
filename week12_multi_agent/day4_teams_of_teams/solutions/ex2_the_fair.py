"""Day 4, exercise 2: the summer fair. (Reference solution)

The organiser of the Grafholt summer fair, a supervisor, hands the work
to two teams. The games team is a team of its own: a games master, a
supervisor, over the archery judge and the tug-of-war judge. The food
team is one agent. Every part is done for you. Write build_graph(),
which puts the teams under the organiser.

    START -> organiser -> (route_from_organiser) -> games -> organiser
                                                 -> food -> organiser
                                                 -> END

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_fair.py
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

REQUEST = 'Set up the summer fair: two contests, and food for a hundred people.'
MAX_ROUNDS = 4

ORGANISER_PROMPT = (
    'You organise the Grafholt summer fair. You never do the work yourself. Choose who acts '
    'next: the games team, who set up archery targets and the tug of war, or the food team, '
    'who order pies and cider for a number of people. Choose done once both have reported. '
    'Give the team you choose a short task that it can do, in one sentence that says how '
    'many people.'
    " A team that has reported has done its part, so don't choose it again."
)
GAMES_MASTER_PROMPT = (
    'You are the games master. You never judge yourself. Choose who acts next: the archery '
    'judge, the tug_of_war judge, or done when both contests are set up.'
    " A judge who has answered has done their part, so don't choose them again."
)
ARCHERY_PROMPT = (
    'You judge archery, and nothing else. Call set_targets with 4 lanes, then report what it '
    'told you, in one sentence.'
)
TUG_PROMPT = (
    'You judge the tug of war, and nothing else. Call set_rope, then report what it told '
    'you, in one sentence.'
)
FOOD_PROMPT = (
    'You run the food stalls, and nothing else. Call order_food with the number of people, '
    'then report what it told you, in one sentence.'
)


@tool
def set_targets(lanes: int) -> str:
    """Set up archery targets in a number of lanes."""
    return f'{lanes} targets are set up, thirty paces away.'


@tool
def set_rope() -> str:
    """Lay out the rope for the tug of war."""
    return 'The rope is laid out across the mud pit.'


@tool
def order_food(people: int) -> str:
    """Order pies and cider for a number of people."""
    return f'{people} pies and {people // 2} jugs of cider are ordered.'


# ---------- Done for you: the games team ----------


def who_answered(messages: list[BaseMessage]) -> str:
    """Done for you. The names of everyone who has answered so far, like 'cook, baker'."""
    names = []
    for message in messages:
        if message.type == 'ai' and message.text and message.name not in names:
            names.append(message.name)

    return ', '.join(names) or 'nobody yet'


class GamesState(MessagesState):
    next: str
    rounds: int


class GamesChoice(BaseModel):
    next: Literal['archery', 'tug_of_war', 'done'] = Field(description='Who acts next, or done.')


def build_games_team(model: BaseChatModel) -> CompiledStateGraph:
    """Done for you. A team of its own: the games master over two judges."""
    chooser = model.with_structured_output(GamesChoice, include_raw=True)

    def games_master(state: GamesState) -> dict:
        prompt = [
            SystemMessage(GAMES_MASTER_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        choice = chooser.invoke(prompt)['parsed']
        next_judge = choice.next if choice else 'done'
        update = {'next': next_judge, 'rounds': state.get('rounds', 0) + 1}
        if next_judge != 'done':
            update['messages'] = [HumanMessage(f'Over to you, {next_judge}.', name='games_master')]

        return update

    def route_from_games_master(state: GamesState) -> Literal['archery', 'tug_of_war', '__end__']:
        if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
            return END

        return state['next']

    builder = StateGraph(GamesState)
    builder.add_node('games_master', games_master)
    builder.add_node(
        'archery', create_agent(model, [set_targets], system_prompt=ARCHERY_PROMPT, name='archery')
    )
    builder.add_node(
        'tug_of_war', create_agent(model, [set_rope], system_prompt=TUG_PROMPT, name='tug_of_war')
    )
    builder.add_edge(START, 'games_master')
    builder.add_conditional_edges('games_master', route_from_games_master)
    builder.add_edge('archery', 'games_master')
    builder.add_edge('tug_of_war', 'games_master')
    return builder.compile()


# ---------- Done for you: the organiser, and calling a team ----------


class FairState(MessagesState):
    next: str
    task: str
    rounds: int


class Choice(BaseModel):
    next: Literal['games', 'food', 'done'] = Field(description='Who acts next, or done.')
    task: str = Field(description='A one-sentence task for that team, or empty if done.')


def make_organiser(model: BaseChatModel):
    """Done for you."""
    chooser = model.with_structured_output(Choice, include_raw=True)

    def organiser(state: FairState) -> dict:
        prompt = [
            SystemMessage(ORGANISER_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        choice = chooser.invoke(prompt)['parsed'] or Choice(next='done', task='')
        task = '' if choice.next == 'done' else choice.task
        print(f'organiser: {choice.next} {task}'.rstrip())
        return {'next': choice.next, 'task': choice.task, 'rounds': state.get('rounds', 0) + 1}

    return organiser


def route_from_organiser(state: FairState) -> Literal['games', 'food', '__end__']:
    """Done for you."""
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


def report(messages: list[BaseMessage]) -> str:
    """Done for you."""
    return ' '.join(message.text for message in messages if message.type == 'ai' and message.text)


def make_team_node(team: CompiledStateGraph, name: str):
    """Done for you. As in the expedition."""

    def call_team(state: FairState) -> dict:
        result = team.invoke({'messages': [HumanMessage(state['task'])]})
        return {'messages': [AIMessage(report(result['messages']), name=name)]}

    return call_team


# ---------- Your part ----------


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    """Build and compile the fair, with FairState:

    1. The food team is one agent: create_agent() with order_food,
       system_prompt=FOOD_PROMPT and name='food'.
    2. Add three nodes: 'organiser', from make_organiser(model); 'games',
       from make_team_node(build_games_team(model), 'games'); and 'food',
       from make_team_node() with the food agent.
    3. Edges: START to organiser. Conditional edges from organiser, with
       route_from_organiser. An edge from each team back to organiser."""
    food = create_agent(model, [order_food], system_prompt=FOOD_PROMPT, name='food')

    builder = StateGraph(FairState)
    builder.add_node('organiser', make_organiser(model))
    builder.add_node('games', make_team_node(build_games_team(model), 'games'))
    builder.add_node('food', make_team_node(food, 'food'))
    builder.add_edge(START, 'organiser')
    builder.add_conditional_edges('organiser', route_from_organiser)
    builder.add_edge('games', 'organiser')
    builder.add_edge('food', 'organiser')
    return builder.compile()


def main() -> None:
    print(f'The request: {REQUEST}')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(REQUEST)]})
    print(f'\nThe organiser saw {len(result["messages"])} messages:')
    for message in result['messages'][1:]:
        print(f'  {message.name}: {message.text}')


if __name__ == '__main__':
    main()
