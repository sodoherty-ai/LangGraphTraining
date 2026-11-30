"""Day 1 demo: the guild hall.

Run it from this day's folder, after setting up .env:
    uv run demos/the_guild_hall.py

A traveller asks the adventurers' guild a question with two parts. First
one agent, with every tool, answers it. Then a team answers it: the guild
master, a supervisor, passes each part to a specialist, the cartographer
or the quartermaster. Both print every step, and count the model calls.
The numbered comments match the lesson.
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

QUESTION = 'How far is it to Millbrook, and what will two torches and a rope cost?'
DISTANCES = {'millbrook': 12, 'stonebridge': 30, 'the watchtower': 8}
PRICES = {'torch': 5, 'rope': 8, 'potion': 12}
MAX_ROUNDS = 4  # the guild master's turns, so the team can never loop forever

GUILD_PROMPT = (
    'You answer travellers at the adventurers guild in Grafholt. Use distance to find '
    'how far a town is, and price to find what supplies cost. Answer in one or two sentences.'
)
CARTOGRAPHER_PROMPT = (
    'You are the guild cartographer. Use distance to find how far a town is, '
    'and answer in one sentence. Answer only the part about distances, and say nothing else.'
)
QUARTERMASTER_PROMPT = (
    'You are the guild quartermaster. Use price to find what supplies cost, '
    'and answer in one sentence with the total. Answer only the part about supplies, and say '
    'nothing else.'
)
MASTER_PROMPT = (
    'You are the guild master. You never answer travellers yourself. Read the '
    'conversation, and choose who acts next: the cartographer for distances, the '
    'quartermaster for supplies, or done when every part of the question is answered.'
    " A worker who has answered has done their part, so don't choose them again."
)


@tool
def distance(town: str) -> str:
    """How many miles it is from Grafholt to a town."""
    miles = DISTANCES.get(town.strip().lower())
    return f'{town} is {miles} miles away.' if miles else f'No map shows {town}.'


@tool
def price(item: str) -> str:
    """What one of an item costs at the guild store, in gold."""
    gold = PRICES.get(item.strip().lower().removesuffix('es').removesuffix('s'))
    return f'One {item} costs {gold} gold.' if gold else f'The store has no {item}.'


# 1. One agent with every tool.
def build_one_agent(model: BaseChatModel) -> CompiledStateGraph:
    return create_agent(model, [distance, price], system_prompt=GUILD_PROMPT, name='guild')


# 2. The team's state: the messages, plus who acts next and how many rounds.
class GuildState(MessagesState):
    next: str
    rounds: int


def who_answered(messages: list[BaseMessage]) -> str:
    """The names of everyone who has answered so far, like 'cook, baker'."""
    names = []
    for message in messages:
        if message.type == 'ai' and message.text and message.name not in names:
            names.append(message.name)

    return ', '.join(names) or 'nobody yet'


class Choice(BaseModel):
    next: Literal['cartographer', 'quartermaster', 'done'] = Field(
        description='Who acts next, or done if the question is fully answered.'
    )


# 3. The supervisor: a node that chooses who acts next, with structured output.
def make_guild_master(model: BaseChatModel):
    chooser = model.with_structured_output(Choice, include_raw=True)

    def guild_master(state: GuildState) -> dict:
        prompt = [
            SystemMessage(MASTER_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who acts next?'),
        ]
        result = chooser.invoke(prompt)
        choice = result['parsed']
        next_worker = choice.next if choice else 'done'
        print(f'  guild master: {next_worker}')

        update = {'next': next_worker, 'rounds': state.get('rounds', 0) + 1}
        if next_worker != 'done':
            # The handover goes into the conversation, so the worker knows it's their turn.
            update['messages'] = [
                HumanMessage(
                    f'{next_worker.title()}, please answer your part.', name='guild_master'
                )
            ]

        return update

    return guild_master


# 4. The router: go where the guild master chose, but stop after MAX_ROUNDS.
def route_from_master(state: GuildState) -> Literal['cartographer', 'quartermaster', '__end__']:
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


# 5. Each worker is an agent of its own, added as a node, and reports back.
def build_team(model: BaseChatModel) -> CompiledStateGraph:
    cartographer = create_agent(
        model, [distance], system_prompt=CARTOGRAPHER_PROMPT, name='cartographer'
    )
    quartermaster = create_agent(
        model, [price], system_prompt=QUARTERMASTER_PROMPT, name='quartermaster'
    )

    builder = StateGraph(GuildState)
    builder.add_node('guild_master', make_guild_master(model))
    builder.add_node('cartographer', cartographer)
    builder.add_node('quartermaster', quartermaster)
    builder.add_edge(START, 'guild_master')
    builder.add_conditional_edges('guild_master', route_from_master)
    builder.add_edge('cartographer', 'guild_master')
    builder.add_edge('quartermaster', 'guild_master')
    return builder.compile()


def ask(graph: CompiledStateGraph) -> int:
    """Ask QUESTION, print each agent's answer as it comes, and return how
    many times the model was called."""
    calls = 0
    seen = set()  # each worker's update holds the whole conversation, so skip ones already shown
    for update in graph.stream({'messages': [HumanMessage(QUESTION)]}, stream_mode='updates'):
        for node, changes in update.items():
            if node == 'guild_master':
                calls += 1
                continue

            for message in changes.get('messages', []):
                if message.id in seen:
                    continue
                seen.add(message.id)

                if message.type == 'ai':
                    calls += 1
                    if message.text:
                        print(f'  {message.name}: {message.text}')

    return calls


def main() -> None:
    model = get_model()
    print(f'The traveller asks: {QUESTION}\n')

    print('One agent, with every tool:')
    one_agent_calls = ask(build_one_agent(model))
    print(f'Model calls: {one_agent_calls}\n')

    print('A team, with a supervisor:')
    team_calls = ask(build_team(model))
    print(f'Model calls: {team_calls}')


if __name__ == '__main__':
    main()
