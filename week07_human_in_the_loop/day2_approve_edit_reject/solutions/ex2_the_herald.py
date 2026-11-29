"""Day 2, exercise 2: the herald. (Reference solution)

The herald drafts an announcement for the market square. The mayor can
approve it, edit it, or send it back with a note, and the herald tries
again until the mayor is happy.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import Literal, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt


class HeraldState(TypedDict):
    news: str
    note: str  # the mayor's note on the last draft, if any
    drafts: int  # how many drafts the herald has written
    draft: str
    announced: str


def draft_announcement(state: HeraldState) -> dict:
    """Done for you. Write a draft, taking the mayor's note into account."""
    draft = f'Hear ye, hear ye! {state['news']}'
    if state['note']:
        draft = f'{draft} ({state['note']})'

    return {'draft': draft, 'drafts': state['drafts'] + 1}


def review(state: HeraldState) -> Command[Literal['announce', 'draft_announcement']]:
    """Show the mayor the draft with interrupt(), passing this dict:
        {'question': 'May the herald announce this?',
         'draft': <the draft>,
         'actions': ['approve', 'edit', 'redo']}

    The answer is a dict with an 'action' key.
        'approve' -> go to 'announce'
        'edit'    -> set the draft to the answer's 'text', then go to 'announce'
        'redo'    -> set the note to the answer's 'note', then go back to
                     'draft_announcement' for another try
    """
    decision = interrupt(
        {
            'question': 'May the herald announce this?',
            'draft': state['draft'],
            'actions': ['approve', 'edit', 'redo'],
        }
    )
    if decision['action'] == 'approve':
        return Command(goto='announce')

    if decision['action'] == 'edit':
        return Command(update={'draft': decision['text']}, goto='announce')

    return Command(update={'note': decision['note']}, goto='draft_announcement')


def announce(state: HeraldState) -> dict:
    """Done for you."""
    return {'announced': state['draft']}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """START -> draft_announcement -> review. review returns a Command,
    so it needs no edges out of it. announce -> END. Compile with the
    checkpointer."""
    builder = StateGraph(HeraldState)
    builder.add_node(draft_announcement)
    builder.add_node(review)
    builder.add_node(announce)
    builder.add_edge(START, 'draft_announcement')
    builder.add_edge('draft_announcement', 'review')
    builder.add_edge('announce', END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    graph = build_graph(InMemorySaver())
    config = {'configurable': {'thread_id': 'market-day'}}
    start = {
        'news': 'The fair opens at noon.',
        'note': '',
        'drafts': 0,
        'draft': '',
        'announced': '',
    }
    result = graph.invoke(start, config)
    while '__interrupt__' in result:
        print('Draft:', result['__interrupt__'][0].value['draft'])
        choice = input('approve, edit or redo? ').strip().lower()
        if choice == 'edit':
            decision = {'action': 'edit', 'text': input('Your words: ')}
        elif choice == 'redo':
            decision = {'action': 'redo', 'note': input('Your note for the herald: ')}
        else:
            decision = {'action': 'approve'}
        result = graph.invoke(Command(resume=decision), config)
    print(f'After {result['drafts']} drafts, the herald cries: {result['announced']}')
