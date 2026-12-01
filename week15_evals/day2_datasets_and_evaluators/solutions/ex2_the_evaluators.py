"""Day 2, exercise 2: score the librarian.

Exercise 1 made a dataset from the librarian's real visits. Now write
two evaluators, and run the librarian through the dataset:

- names_the_shelf: did she pass on what find_book said?
- one_sentence: did she answer in one sentence, as her prompt asks?

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, after exercise 1 and setting up .env:
    uv run exercises/ex2_the_evaluators.py
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from langchain.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from grafholt.evals import evaluate, load_dataset, print_report
from grafholt.llm import get_model

DATASET = Path(__file__).parent / 'library_dataset.json'
NOT_HERE = 'not in the library'
LIBRARIAN_PROMPT = (
    'You are the librarian of Grafholt. Use the find_book tool to look up any book a '
    'visitor asks about, then answer in one short, friendly sentence.'
)
SHELVES = {
    'herbs of the whispering wood': 'shelf 3, by the window',
    'one hundred pies': 'shelf 7, near the fire',
}


def names_the_shelf(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Did the librarian pass on what find_book said? The shelf is in
    reference_outputs['shelf'], and her answer in outputs['answer'].
    Compare in lower case.

    - If the shelf is NOT_HERE, the score is True when the answer has
      'not' or "n't" in it, and doesn't have the word 'shelf'. The
      comment is 'expected: not in the library'.
    - Otherwise, the place is the shelf up to its first comma, like
      'shelf 3'. Tip: shelf.split(',')[0]. The score is True when the
      place is in the answer. The comment is f'expected: {place}'.

    Return {'key': 'names_the_shelf', 'score': ..., 'comment': ...}."""
    answer = outputs['answer'].lower()
    shelf = reference_outputs['shelf']
    if shelf == NOT_HERE:
        says_no = 'not' in answer or "n't" in answer
        score = says_no and 'shelf' not in answer
        return {'key': 'names_the_shelf', 'score': score, 'comment': f'expected: {NOT_HERE}'}

    place = shelf.split(',')[0]
    return {'key': 'names_the_shelf', 'score': place in answer, 'comment': f'expected: {place}'}


def one_sentence(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Did the librarian answer in one sentence? Split the answer into
    sentences with re.split(r'[.!?]+', answer): re.split() cuts text
    wherever the pattern matches, and r'[.!?]+' matches one or more of
    . ! and ?. Keep the parts that aren't empty once .strip()ped. The score is True when there's at
    most one. The comment is f'sentences: {count}'.

    Return {'key': 'one_sentence', 'score': ..., 'comment': ...}."""
    parts = re.split(r'[.!?]+', outputs['answer'])
    count = len([part for part in parts if part.strip()])
    return {'key': 'one_sentence', 'score': count <= 1, 'comment': f'sentences: {count}'}


@tool
def find_book(title: str) -> str:
    """Find where a book is kept. title is the book's title."""
    return SHELVES.get(title.strip().lower(), NOT_HERE)


TOOLS = [find_book]


@dataclass
class Context:
    model: BaseChatModel


def librarian(state: MessagesState, runtime: Runtime[Context]) -> dict:
    model = runtime.context.model.bind_tools(TOOLS)
    reply = model.invoke([SystemMessage(LIBRARIAN_PROMPT)] + state['messages'])
    return {'messages': [reply]}


def route_after_librarian(state: MessagesState) -> Literal['tools', '__end__']:
    if state['messages'][-1].tool_calls:
        return 'tools'

    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(librarian)
    builder.add_node('tools', ToolNode(TOOLS))
    builder.add_edge(START, 'librarian')
    builder.add_conditional_edges('librarian', route_after_librarian)
    builder.add_edge('tools', 'librarian')
    return builder.compile()


def main() -> None:
    if not DATASET.exists():
        print('Do exercise 1 first: it makes library_dataset.json.')
        return

    graph = build_graph()
    context = Context(model=get_model())

    def target(inputs: dict) -> dict:
        result = graph.invoke({'messages': [HumanMessage(inputs['question'])]}, context=context)
        return {'answer': result['messages'][-1].text}

    results = evaluate(target, load_dataset(DATASET), [names_the_shelf, one_sentence])
    print_report(results)


if __name__ == '__main__':
    main()
