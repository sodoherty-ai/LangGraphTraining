"""Day 1, exercise 2: the newsroom. (Reference solution)

The Grafholt Gazette is going to print. The editor is a supervisor: she
reads the conversation and chooses who writes next, the reporter or the
weather writer, or says the page is done. Both writers are agents.

    START -> editor -> (route_from_editor) -> reporter -> editor
                                           -> weather_writer -> editor
                                           -> END

Write make_editor(). The rest is done for you.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after setting up .env:
    uv run exercises/ex2_the_newsroom.py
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

REQUEST = "Tomorrow's front page needs the news from Millbrook and the weather."
NEWS = {'millbrook': 'The Millbrook bridge has been mended at last.'}
WEATHER = 'Rain in the morning, then sun.'
MAX_ROUNDS = 4

EDITOR_PROMPT = (
    'You are the editor of the Grafholt Gazette. You never write stories yourself. Read '
    'the conversation, and choose who writes next: the reporter for news, the '
    'weather_writer for the weather, or done when every part of the page is written.'
    " A writer who has answered has done their part, so don't choose them again."
)
REPORTER_PROMPT = (
    'You are a reporter. Use news, and write only the news, in one sentence. Say nothing '
    'about the weather: the weather writer does that.'
)
WEATHER_PROMPT = (
    'You write the weather. Always use forecast, never make the weather up, and write only '
    'the weather, in one sentence.'
)


@tool
def news(town: str) -> str:
    """The latest news from a town."""
    return NEWS.get(town.strip().lower(), f'Nothing has happened in {town}.')


@tool
def forecast() -> str:
    """Tomorrow's weather in Grafholt."""
    return WEATHER


def who_answered(messages: list[BaseMessage]) -> str:
    """Done for you. The names of everyone who has answered so far, like 'cook, baker'."""
    names = []
    for message in messages:
        if message.type == 'ai' and message.text and message.name not in names:
            names.append(message.name)

    return ', '.join(names) or 'nobody yet'


class NewsroomState(MessagesState):
    next: str
    rounds: int


class Choice(BaseModel):
    next: Literal['reporter', 'weather_writer', 'done'] = Field(
        description='Who writes next, or done if the page is finished.'
    )


def make_editor(model: BaseChatModel):
    """Return the editor node, a supervisor.

    Outside the node, make the chooser once:
        chooser = model.with_structured_output(Choice, include_raw=True)

    Inside it, editor(state):
    1. Invoke the chooser with SystemMessage(EDITOR_PROMPT), then every
       message in state['messages'], then a HumanMessage that says who
       has answered, using who_answered():
           f'Answered so far: {who_answered(state["messages"])}. Who writes next?'
    2. The choice is the result's 'parsed'. If the model's reply didn't
       fit Choice, parsed is None: then the next writer is 'done', so a
       bad reply ends the page instead of crashing it.
    3. print(f'  editor: {next_writer}')
    4. Return 'next', and 'rounds' one higher than before
       (state.get('rounds', 0) + 1).
    5. Unless the choice is 'done', also return 'messages': a list of one
       HumanMessage(f'Over to you, {next_writer}.', name='editor'), so the
       writer knows it's their turn."""
    chooser = model.with_structured_output(Choice, include_raw=True)

    def editor(state: NewsroomState) -> dict:
        prompt = [
            SystemMessage(EDITOR_PROMPT),
            *state['messages'],
            HumanMessage(f'Answered so far: {who_answered(state["messages"])}. Who writes next?'),
        ]
        choice = chooser.invoke(prompt)['parsed']
        next_writer = choice.next if choice else 'done'
        print(f'  editor: {next_writer}')

        update = {'next': next_writer, 'rounds': state.get('rounds', 0) + 1}
        if next_writer != 'done':
            update['messages'] = [HumanMessage(f'Over to you, {next_writer}.', name='editor')]

        return update

    return editor


def route_from_editor(state: NewsroomState) -> Literal['reporter', 'weather_writer', '__end__']:
    """Done for you."""
    if state['next'] == 'done' or state['rounds'] >= MAX_ROUNDS:
        return END

    return state['next']


def build_graph(model: BaseChatModel) -> CompiledStateGraph:
    """Done for you."""
    reporter = create_agent(model, [news], system_prompt=REPORTER_PROMPT, name='reporter')
    weather_writer = create_agent(
        model, [forecast], system_prompt=WEATHER_PROMPT, name='weather_writer'
    )

    builder = StateGraph(NewsroomState)
    builder.add_node('editor', make_editor(model))
    builder.add_node('reporter', reporter)
    builder.add_node('weather_writer', weather_writer)

    builder.add_edge(START, 'editor')
    builder.add_conditional_edges('editor', route_from_editor)
    builder.add_edge('reporter', 'editor')
    builder.add_edge('weather_writer', 'editor')
    return builder.compile()


def main() -> None:
    print(f'The page: {REQUEST}')
    result = build_graph(get_model()).invoke({'messages': [HumanMessage(REQUEST)]})
    for message in result['messages']:
        if message.type == 'ai' and message.text:
            print(f'  {message.name}: {message.text}')


if __name__ == '__main__':
    main()
