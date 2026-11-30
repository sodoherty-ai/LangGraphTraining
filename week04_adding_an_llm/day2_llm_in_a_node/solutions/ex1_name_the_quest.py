"""Day 2, exercise 1: name the quest. (Reference solution)

A one-node graph asks the model for a grand title for a hero's quest.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

TITLE_PROMPT = (
    'Invent a grand title for this quest, like "The Siege of Ashford". '
    'The hero is {hero}. The quest: {quest}. Reply with the title only.'
)


class QuestState(TypedDict, total=False):
    hero: str
    quest: str
    title: str


@dataclass
class Context:
    model: BaseChatModel


def name_quest(state: QuestState, runtime: Runtime[Context]) -> dict:
    """Ask the model for a title, and return it as {'title': ...}.

    1. Fill in TITLE_PROMPT with the hero and quest from the state
    2. Invoke runtime.context.model with it
    3. Models often add spaces, new lines or quote marks around a title.
       Return the reply's text with those trimmed off both ends:
       reply.text.strip().strip('"')
    """
    prompt = TITLE_PROMPT.format(hero=state['hero'], quest=state['quest'])
    reply = runtime.context.model.invoke(prompt)
    return {'title': reply.text.strip().strip('"')}


def build_graph() -> CompiledStateGraph:
    """The edges are done. Add context_schema=Context to StateGraph(), so
    the graph knows what context to expect."""
    builder = StateGraph(QuestState, context_schema=Context)
    builder.add_node(name_quest)
    builder.add_edge(START, 'name_quest')
    builder.add_edge('name_quest', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    state = {'hero': 'Mara the rogue', 'quest': 'steal back a stolen bell from a goblin king'}
    print(graph.invoke(state, context=Context(model=get_model())))
