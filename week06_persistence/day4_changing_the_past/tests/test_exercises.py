"""Tests for day 4's exercises.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

# ---------- Exercise 1: the healer ----------


def test_ex1_potion_adds_hp(load):
    exercise = load('ex1_the_healer')
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'tam'}}
    graph.invoke({'hp': 10}, config)
    assert exercise.give_potion(graph, config) == 12
    assert graph.get_state(config).values['hp'] == 12, 'change the saved state'
    assert graph.get_state(config).values['place'] == 'the Watchtower'


def test_ex1_potion_runs_no_nodes(load):
    exercise = load('ex1_the_healer')
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'tam'}}
    graph.invoke({'hp': 10}, config)
    exercise.give_potion(graph, config)
    assert graph.get_state(config).next == (), 'use update_state(), not invoke()'


def test_ex1_start_at_camp_waits_to_march(load):
    exercise = load('ex1_the_healer')
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'mara'}}
    exercise.start_at_camp(graph, config, 20)
    snapshot = graph.get_state(config)
    assert snapshot.values == {'hp': 20, 'place': 'the camp'}
    assert snapshot.next == ('march',), "pass as_node='make_camp'"


def test_ex1_the_new_hero_can_march(load):
    exercise = load('ex1_the_healer')
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'mara'}}
    exercise.start_at_camp(graph, config, 20)
    assert graph.invoke(None, config) == {'hp': 17, 'place': 'the Watchtower'}


# ---------- Exercise 2: what if? ----------


def wrong_guess(exercise):
    graph = exercise.build_graph()
    config = {'configurable': {'thread_id': 'bridge'}}
    graph.invoke({'guess': 'a tree'}, config)
    return graph, config


def test_ex2_a_better_guess_crosses(load):
    exercise = load('ex2_what_if')
    graph, config = wrong_guess(exercise)
    result = exercise.what_if(graph, config, 'judge', {'guess': 'a mountain'})
    assert result['crossed'] is True
    assert result['riddle'] == exercise.RIDDLE


def test_ex2_the_fork_becomes_the_newest_save(load):
    exercise = load('ex2_what_if')
    graph, config = wrong_guess(exercise)
    exercise.what_if(graph, config, 'judge', {'guess': 'a mountain'})
    assert graph.get_state(config).values['guess'] == 'a mountain'


def test_ex2_the_first_story_is_still_in_the_history(load):
    exercise = load('ex2_what_if')
    graph, config = wrong_guess(exercise)
    exercise.what_if(graph, config, 'judge', {'guess': 'a mountain'})
    history = graph.get_state_history(config)
    finished = [snapshot.values for snapshot in history if not snapshot.next]
    assert {values['guess'] for values in finished} == {'a tree', 'a mountain'}
