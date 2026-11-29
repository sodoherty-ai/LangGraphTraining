"""Day 1, exercise 2: quiz results, with a path map. (Reference solution)

A graph marks a quiz and hands out the right reward:

    START -> mark -> (route_by_grade) -> award_medal | award_certificate | offer_retry -> END

This time the router returns a short label, and a path map turns the
label into a node name.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class QuizState(TypedDict, total=False):
    answers: list[bool]
    score: int
    reward: str


def mark(state: QuizState) -> dict:
    return {'score': sum(state['answers'])}


def award_medal(state: QuizState) -> dict:
    return {'reward': 'a gold medal'}


def award_certificate(state: QuizState) -> dict:
    return {'reward': 'a certificate'}


def offer_retry(state: QuizState) -> dict:
    return {'reward': 'another try'}


def route_by_grade(state: QuizState) -> Literal['distinction', 'pass', 'fail']:
    """Return a label for the score.

    score of 9 or more   -> 'distinction'
    score of 5 to 8      -> 'pass'
    anything lower       -> 'fail'
    """
    if state['score'] >= 9:
        return 'distinction'

    if state['score'] >= 5:
        return 'pass'

    return 'fail'


def build_graph() -> CompiledStateGraph:
    """Add a conditional edge from 'mark' using route_by_grade, with a path map:

    'distinction' -> 'award_medal'
    'pass'        -> 'award_certificate'
    'fail'        -> 'offer_retry'
    """
    builder = StateGraph(QuizState)
    builder.add_node(mark)
    builder.add_node(award_medal)
    builder.add_node(award_certificate)
    builder.add_node(offer_retry)
    builder.add_edge(START, 'mark')
    builder.add_conditional_edges(
        'mark',
        route_by_grade,
        {'distinction': 'award_medal', 'pass': 'award_certificate', 'fail': 'offer_retry'},
    )
    builder.add_edge('award_medal', END)
    builder.add_edge('award_certificate', END)
    builder.add_edge('offer_retry', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    print(graph.invoke({'answers': [True] * 9 + [False]}))
    print(graph.invoke({'answers': [True] * 6 + [False] * 4}))
