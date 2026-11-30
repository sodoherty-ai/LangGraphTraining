"""Tests for day 1's exercises.

No models today, so these are free and give the same results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

# ---------- Exercise 1: the smithy ----------


def test_ex1_the_forge_on_its_own(load):
    exercise = load('ex1_the_smithy')
    result = exercise.build_forge().invoke({'metal': 'iron'})
    assert result['blade'] == 'a tempered iron blade', 'heat_metal, then hammer, then quench'
    assert result['heat'] == exercise.WATER_HEAT


def test_ex1_the_order(load):
    exercise = load('ex1_the_smithy')
    result = exercise.build_graph().invoke({'customer': 'Ada', 'metal': 'bronze'})
    assert result['blade'] == 'a tempered bronze blade', 'the forge shares metal and blade'
    assert result['note'] == 'Ada collects a tempered bronze blade.'
    assert 'heat' not in result, "heat is the forge's own key: the order book never sees it"


def test_ex1_the_forge_is_a_node(load):
    exercise = load('ex1_the_smithy')
    graph = exercise.build_graph()
    assert set(graph.get_graph().nodes) >= {'take_order', 'forge', 'hand_over'}
    inside = set(graph.get_graph(xray=True).nodes)
    assert {'forge:heat_metal', 'forge:hammer', 'forge:quench'} <= inside, (
        "add the compiled graph from build_forge() as a node named 'forge'"
    )


# ---------- Exercise 2: the town crier ----------


def test_ex2_no_line_comes_out_twice(load):
    exercise = load('ex2_the_town_crier')
    result = exercise.build_graph().invoke({'news': ['Good morning.'], 'town': 'Lanternfell'})
    assert result['news'] == [
        'Good morning.',
        'The mill is turning again.',
        'The ferry runs at dawn tomorrow.',
        'Ding! Ding! Ding!',
        'Hear ye, people of Lanternfell! The news is read.',
    ]


def test_ex2_the_crier_takes_in_only_the_town(load):
    exercise = load('ex2_the_town_crier')
    assert exercise.CrierInput.__annotations__ == {'town': str}
    result = exercise.build_crier().invoke({'news': ['Old news.'], 'town': 'Mossbank'})
    assert result['news'] == [
        'Ding! Ding! Ding!',
        'Hear ye, people of Mossbank! The news is read.',
    ], 'pass input_schema=CrierInput, so the old news never goes in'
