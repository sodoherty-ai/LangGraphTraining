"""Day 3 demo: structured output and a router.

Run it from this day's folder:
    uv run demos/sort_the_post.py

The model sorts each letter into a category, then a week 3 router sends
it to the right desk. The numbered comments match the lesson.
"""

from dataclasses import dataclass
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from lanternfell.llm import get_model

SORT_PROMPT = (
    'You sort the post at the Lanternfell town hall. Read the letter and choose the desk '
    'that should deal with it: taxes, complaints or weddings.'
)


# 1. A Literal field means the model can only pick from this list.
class Sorting(BaseModel):
    """Which desk at the town hall should deal with a letter."""

    desk: Literal['taxes', 'complaints', 'weddings'] = Field(
        description='taxes for money owed or paid, complaints for problems, '
        'weddings for anything about getting married'
    )


class PostState(TypedDict, total=False):
    letter: str
    sorting: Sorting
    reply: str


@dataclass
class Context:
    model: BaseChatModel


# 2. The model makes the decision, and the node stores it in the state.
#    The system prompt says what the job is. Don't rely on the class alone.
def sort_letter(state: PostState, runtime: Runtime[Context]) -> dict:
    sorter = runtime.context.model.with_structured_output(Sorting)
    messages = [SystemMessage(SORT_PROMPT), HumanMessage(state['letter'])]
    return {'sorting': sorter.invoke(messages)}


# 3. The router is plain Python, exactly like week 3. It can trust the
#    desk is one of the three names, because of the Literal.
def route_by_desk(state: PostState) -> Literal['taxes', 'complaints', 'weddings']:
    return state['sorting'].desk


def taxes(state: PostState) -> dict:
    return {'reply': 'The tax office will write back within a month.'}


def complaints(state: PostState) -> dict:
    return {'reply': 'Your complaint has been noted, and filed.'}


def weddings(state: PostState) -> dict:
    return {'reply': 'Congratulations! The chapel is free on Saturdays.'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(PostState, context_schema=Context)
    builder.add_node(sort_letter)
    builder.add_node(taxes)
    builder.add_node(complaints)
    builder.add_node(weddings)
    builder.add_edge(START, 'sort_letter')
    builder.add_conditional_edges('sort_letter', route_by_desk)
    builder.add_edge('taxes', END)
    builder.add_edge('complaints', END)
    builder.add_edge('weddings', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    context = Context(model=get_model())
    letters = [
        'The bridge on Mill Lane has been broken for weeks and nobody has fixed it!',
        'Elsa and I are getting married in spring. How do we book the chapel?',
        'I think I paid my harvest tithe twice this year.',
    ]
    for letter in letters:
        result = graph.invoke({'letter': letter}, context=context)
        print(f'{result['sorting'].desk:>10}: {result['reply']}')
