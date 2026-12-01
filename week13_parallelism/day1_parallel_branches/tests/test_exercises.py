"""Tests for day 1's exercises.

No model is needed today, so these are free and need no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.errors import InvalidUpdateError

# ---------- Exercise 1: the morning watch ----------


def test_ex1_every_scout_reports(load):
    exercise = load('ex1_the_morning_watch')
    exercise.RIDE_SECONDS = 0
    try:
        result = exercise.build_graph().invoke({'sightings': []})
    except InvalidUpdateError:
        raise AssertionError(
            'three scouts write sightings in one step: give it a reducer, operator.add'
        ) from None

    assert sorted(result['sightings']) == [
        'east: the river ford is flooded',
        'north: wolf tracks by the Watchtower',
        'west: all quiet',
    ]
    assert result['report'].startswith('The scouts report:')


def test_ex1_the_edges(load):
    exercise = load('ex1_the_morning_watch')
    edges = exercise.build_graph().builder.edges
    for scout in ('north', 'east', 'west'):
        assert ('muster', scout) in edges, f'fan out: an edge from muster to {scout}'
        assert (scout, 'report') in edges, f'fan in: an edge from {scout} to report'


def test_ex1_report_runs_once(load):
    exercise = load('ex1_the_morning_watch')
    exercise.RIDE_SECONDS = 0
    updates = list(exercise.build_graph().stream({'sightings': []}, stream_mode='updates'))
    reports = [update for update in updates if 'report' in update]
    assert len(reports) == 1, 'an edge from each scout to report: report runs once, after them'


# ---------- Exercise 2: the counting house ----------


def test_ex2_merge_counts(load):
    exercise = load('ex2_the_counting_house')
    merged = exercise.merge_counts({'red chest': 120}, {'blue chest': 75})
    assert merged == {'red chest': 120, 'blue chest': 75}
    assert exercise.merge_counts({'red chest': 120}, {'red chest': 121}) == {'red chest': 121}


def test_ex2_no_gold_is_lost(load):
    exercise = load('ex2_the_counting_house')
    result = exercise.build_graph().invoke({'counts': {}, 'total': 0})
    assert result['counts'] == {'red chest': 120, 'blue chest': 75, 'iron chest': 300}, (
        'counts should use merge_counts, so every clerk keeps their chest'
    )
    assert result['total'] == 495, 'total should add the counts up: operator.add'
