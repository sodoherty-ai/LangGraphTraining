"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.types import Command

LIMIT = {'recursion_limit': 10}


def path_taken(graph, start: dict) -> list[str]:
    """The names of the nodes that ran, in order."""
    path = []
    for update in graph.stream(start, LIMIT, stream_mode='updates'):
        path.extend(update)

    return path


# ---------- Exercise 1: fix the library ----------


def test_ex1_bug1_return_runs_return_book(load):
    exercise = load('ex1_fix_the_library')
    path = path_taken(exercise.build_graph(), {'request': 'return', 'books': ['Dune']})
    assert path == ['read_request', 'return_book']


def test_ex1_bug1_router_has_a_type_hint(load):
    exercise = load('ex1_fix_the_library')
    hint = exercise.route_request.__annotations__.get('return')
    assert hint is not None, 'route_request needs a Literal return type'


def test_ex1_bug2_borrow_on_the_shelf(load):
    exercise = load('ex1_fix_the_library')
    result = exercise.build_graph().invoke({'request': 'borrow', 'on_shelf': True})
    assert result['stamps'] == 1
    assert result['reply'] == 'Enjoy the book.'


def test_ex1_bug2_borrow_off_the_shelf(load):
    exercise = load('ex1_fix_the_library')
    graph = exercise.build_graph()
    path = path_taken(graph, {'request': 'borrow', 'on_shelf': False})
    assert path == ['read_request', 'borrow', 'waitlist']


def test_ex1_bug3_returns_every_book_once(load):
    exercise = load('ex1_fix_the_library')
    result = exercise.build_graph().invoke({'request': 'return', 'books': ['Dune', 'Emma']}, LIMIT)
    assert result['returned'] == ['Dune', 'Emma']
    assert result['books'] == []


def test_ex1_ask_librarian_still_works(load):
    exercise = load('ex1_fix_the_library')
    result = exercise.build_graph().invoke({'request': 'Where is the loo?'})
    assert result['reply'] == 'A librarian will be with you soon.'


# ---------- Exercise 2: the riddle door ----------


def test_ex2_right_first_time(load):
    exercise = load('ex2_riddle_door')
    result = exercise.solve(['  ECHO '])
    assert result['door'] == 'open'
    assert result['tries'] == 1
    assert result['log'] == ['You say "  ECHO ". The door rumbles.', 'The door swings open.']


def test_ex2_right_on_the_third_try(load):
    exercise = load('ex2_riddle_door')
    result = exercise.solve(['wind', 'shadow', 'echo'])
    assert result['door'] == 'open'
    assert result['tries'] == 3
    assert result['log'][:2] == [
        'You say "wind". Nothing happens.',
        'You say "shadow". Nothing happens.',
    ]


def test_ex2_three_wrong_seals_the_door(load):
    exercise = load('ex2_riddle_door')
    result = exercise.solve(['wind', 'shadow', 'silence', 'echo'])
    assert result['door'] == 'sealed'
    assert result['tries'] == 3
    assert result['log'][-1] == 'The door seals itself shut.'


def test_ex2_running_out_of_guesses_seals_the_door(load):
    exercise = load('ex2_riddle_door')
    result = exercise.solve(['wind'])
    assert result['door'] == 'sealed'
    assert result['tries'] == 1


def test_ex2_check_guess_returns_a_command(load):
    exercise = load('ex2_riddle_door')
    command = exercise.check_guess({'guesses': ['wind', 'echo'], 'tries': 0})
    assert isinstance(command, Command)
    assert command.goto == 'check_guess'
    assert command.update['tries'] == 1
