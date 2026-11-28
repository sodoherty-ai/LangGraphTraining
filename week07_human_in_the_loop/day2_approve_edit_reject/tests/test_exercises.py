"""Tests for day 2's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


def config(thread):
    return {'configurable': {'thread_id': thread}}


# ---------- Exercise 1: the quartermaster ----------


def ask_for_arrows(exercise):
    graph = exercise.build_graph(InMemorySaver())
    start = {'soldier': 'ada', 'request': '20 arrows', 'outcome': ''}
    return graph, graph.invoke(start, config('ada'))


def test_ex1_review_asks_the_captain(load):
    exercise = load('ex1_the_quartermaster')
    _, result = ask_for_arrows(exercise)
    assert '__interrupt__' in result, 'call interrupt() in review'
    assert result['__interrupt__'][0].value == {
        'question': 'Approve this request?',
        'request': '20 arrows',
        'actions': ['approve', 'reject'],
    }


def test_ex1_approve_sends_the_supplies(load):
    exercise = load('ex1_the_quartermaster')
    graph, _ = ask_for_arrows(exercise)
    result = graph.invoke(Command(resume={'action': 'approve'}), config('ada'))
    assert result['outcome'] == 'Sent 20 arrows to ada.'


def test_ex1_reject_refuses_with_the_reason(load):
    exercise = load('ex1_the_quartermaster')
    graph, _ = ask_for_arrows(exercise)
    decision = {'action': 'reject', 'reason': 'we are out of arrows'}
    result = graph.invoke(Command(resume=decision), config('ada'))
    assert result['outcome'] == 'Refused: we are out of arrows'


def test_ex1_nothing_is_sent_before_the_answer(load):
    exercise = load('ex1_the_quartermaster')
    graph, result = ask_for_arrows(exercise)
    assert result['outcome'] == ''
    assert graph.get_state(config('ada')).next == ('review',)


# ---------- Exercise 2: the herald ----------


def start_herald(exercise):
    graph = exercise.build_graph(InMemorySaver())
    start = {'news': 'The fair opens.', 'note': '', 'drafts': 0, 'draft': '', 'announced': ''}
    return graph, graph.invoke(start, config('fair'))


def test_ex2_graph_has_the_nodes_and_checkpointer(load):
    exercise = load('ex2_the_herald')
    checkpointer = InMemorySaver()
    graph = exercise.build_graph(checkpointer)
    assert graph.checkpointer is checkpointer, 'compile with the checkpointer'
    assert {'draft_announcement', 'review', 'announce'} <= set(graph.nodes)


def test_ex2_review_shows_the_draft(load):
    exercise = load('ex2_the_herald')
    _, result = start_herald(exercise)
    assert '__interrupt__' in result, 'START -> draft_announcement -> review, which interrupts'
    assert result['__interrupt__'][0].value == {
        'question': 'May the herald announce this?',
        'draft': 'Hear ye, hear ye! The fair opens.',
        'actions': ['approve', 'edit', 'redo'],
    }


def test_ex2_approve_announces_the_draft(load):
    exercise = load('ex2_the_herald')
    graph, _ = start_herald(exercise)
    result = graph.invoke(Command(resume={'action': 'approve'}), config('fair'))
    assert result['announced'] == 'Hear ye, hear ye! The fair opens.'


def test_ex2_edit_announces_the_mayors_words(load):
    exercise = load('ex2_the_herald')
    graph, _ = start_herald(exercise)
    result = graph.invoke(Command(resume={'action': 'edit', 'text': 'Fair today!'}), config('fair'))
    assert result['announced'] == 'Fair today!'


def test_ex2_redo_drafts_again_until_approved(load):
    exercise = load('ex2_the_herald')
    graph, _ = start_herald(exercise)
    result = graph.invoke(Command(resume={'action': 'redo', 'note': 'at noon'}), config('fair'))
    draft = result['__interrupt__'][0].value['draft']
    assert draft == 'Hear ye, hear ye! The fair opens. (at noon)'
    result = graph.invoke(Command(resume={'action': 'redo', 'note': 'bring coin'}), config('fair'))
    result = graph.invoke(Command(resume={'action': 'approve'}), config('fair'))
    assert result['announced'] == 'Hear ye, hear ye! The fair opens. (bring coin)'
    assert result['drafts'] == 3
