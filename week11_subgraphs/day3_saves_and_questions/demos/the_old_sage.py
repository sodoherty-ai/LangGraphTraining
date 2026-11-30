"""Day 3 demo: the old sage.

Run it from this day's folder:
    uv run demos/the_old_sage.py

The old sage on the hill is a subgraph, called from a node, with a
state of her own. Compiled with checkpointer=True, she remembers every
question each visitor has asked her, from one visit to the next. Each
visitor is a thread. The numbered comments match the lesson.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

VISITS = [
    ('ada', 'Where does the north road go?'),
    ('ada', 'Is the Watchtower safe?'),
    ('bram', 'Where can I buy rope?'),
    ('ada', 'What lives in the Hedge Maze?'),
]


class SageState(TypedDict):
    question: str
    asked: Annotated[list[str], operator.add]  # every question so far
    reply: str


def listen(state: SageState) -> dict:
    return {'asked': [state['question']]}


def answer(state: SageState) -> dict:
    earlier = state['asked'][:-1]
    if not earlier:
        return {'reply': 'A new face! Sit, and ask me again another day.'}

    return {'reply': f'Welcome back. Last time you asked: {earlier[-1]}'}


def build_sage() -> CompiledStateGraph:
    builder = StateGraph(SageState)
    builder.add_node(listen)
    builder.add_node(answer)
    builder.add_edge(START, 'listen')
    builder.add_edge('listen', 'answer')
    builder.add_edge('answer', END)

    # 1. checkpointer=True: keep this subgraph's state from one run of the
    #    parent to the next, in the parent's checkpointer, for each thread.
    return builder.compile(checkpointer=True)


class VisitState(TypedDict):
    question: str
    reply: str


def consult(state: VisitState) -> dict:
    # 2. Called from a node, as on day 2. Only the new question goes in,
    #    but asked still holds the questions from earlier visits.
    result = build_sage().invoke({'question': state['question']})
    return {'reply': result['reply']}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(VisitState)
    builder.add_node(consult)
    builder.add_edge(START, 'consult')
    builder.add_edge('consult', END)

    # 3. The parent's checkpointer keeps the sage's saves too.
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph()
    for visitor, question in VISITS:
        # 4. Each visitor is a thread, so each has their own sage memories.
        config = {'configurable': {'thread_id': visitor}}
        result = graph.invoke({'question': question}, config)
        print(f'{visitor.title()} asks: {question}')
        print(f'  The sage: {result["reply"]}')


if __name__ == '__main__':
    main()
