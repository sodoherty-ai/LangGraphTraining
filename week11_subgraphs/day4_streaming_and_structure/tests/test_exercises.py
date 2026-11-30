"""Tests for day 4's exercises.

These use fake models, so they're free, need no .env, and give the same
results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

# ---------- Exercise 1: the night watch ----------


def test_ex1_who_the_captain(load):
    exercise = load('ex1_the_night_watch')
    assert exercise.who(()) == 'captain'


def test_ex1_who_a_patrol(load):
    exercise = load('ex1_the_night_watch')
    assert exercise.who(('gate_watch:1f0c3a9e-77',)) == 'gate_watch'


def test_ex1_the_night_log(load):
    exercise = load('ex1_the_night_watch')
    lines = exercise.night_log(exercise.build_graph(), {'lanterns': 0, 'all_quiet': False})
    assert lines == [
        'captain: muster',
        'gate_watch: check_gate',
        'gate_watch: light_lantern',
        'captain: gate_watch',
        'wall_watch: walk_wall',
        'captain: wall_watch',
        'captain: dismiss',
    ], "stream with subgraphs=True, so the patrols' own steps are in the log"


# ---------- Exercise 2: the storyteller ----------


def test_ex2_only_the_story(load, fake_model):
    exercise = load('ex2_the_storyteller')
    model = fake_model('A fox lived in the maze.', 'The Maze Fox')
    words = exercise.story_words(
        exercise.build_graph(), {'subject': 'a fox'}, exercise.Context(model=model)
    )
    assert ''.join(words) == 'A fox lived in the maze.', (
        "pass on only the pieces whose namespace starts with 'storyteller:'"
    )


def test_ex2_one_piece_at_a_time(load, fake_model):
    exercise = load('ex2_the_storyteller')
    model = fake_model('A fox lived in the maze.', 'The Maze Fox')
    words = list(
        exercise.story_words(
            exercise.build_graph(), {'subject': 'a fox'}, exercise.Context(model=model)
        )
    )
    assert words[:3] == ['A', ' ', 'fox'], "stream with stream_mode='messages'"
    assert len(model.prompts) == 2, 'the whole evening still runs, title and all'
