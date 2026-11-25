"""Day 4, exercise 2: the secret recipe. (Reference solution)

The cook picks a secret ingredient and hands it to the brewer. Make the
secret ingredient private, so it never appears in the graph's result.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class StewState(TypedDict, total=False):
    guest: str
    stew: str


class RecipeNote(TypedDict):
    """The private note passed from cook to brew. It has one key,
    `secret_ingredient`, a str."""

    secret_ingredient: str


def cook(state: StewState) -> dict:
    return {'secret_ingredient': 'moonberries'}


def brew(state: RecipeNote) -> dict:
    """Change the type hint on `state` from StewState to RecipeNote.

    That type hint is what makes LangGraph create the private key. Without
    it, cook's 'secret_ingredient' is quietly dropped, and this node fails
    with a KeyError. The stew text is already right.
    """
    return {'stew': f'a stew with a hint of {state['secret_ingredient']}'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(StewState)
    builder.add_sequence([cook, brew])
    builder.add_edge(START, 'cook')
    builder.add_edge('brew', END)
    return builder.compile()


if __name__ == '__main__':
    print(build_graph().invoke({'guest': 'Ada'}))
