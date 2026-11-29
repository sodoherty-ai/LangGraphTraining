"""Tests for day 2's exercises.

These use fake models, so they're free and need no .env. A fake model
streams its reply one word (or space) at a time, as a real one would.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

FORTUNE = 'A silver ring waits where the river bends.'
HEADLINE = 'Miller finds lost cat'
PROCLAMATION = 'Hear ye! The cat is found! Rejoice!'


# ---------- Exercise 1: the fortune teller ----------


def test_ex1_foretell_streams_the_whole_fortune(load, fake_model):
    exercise = load('ex1_the_fortune_teller')
    context = exercise.Context(model=fake_model(FORTUNE))
    pieces = list(exercise.foretell(exercise.build_graph(), 'Will I find it?', context))
    assert ''.join(pieces) == FORTUNE


def test_ex1_foretell_gives_it_piece_by_piece(load, fake_model):
    exercise = load('ex1_the_fortune_teller')
    context = exercise.Context(model=fake_model(FORTUNE))
    pieces = list(exercise.foretell(exercise.build_graph(), 'Will I find it?', context))
    assert len(pieces) > 1, "use stream_mode='messages', so the words come one at a time"


def test_ex1_foretell_skips_empty_pieces(load, fake_model):
    exercise = load('ex1_the_fortune_teller')
    context = exercise.Context(model=fake_model(FORTUNE))
    pieces = list(exercise.foretell(exercise.build_graph(), 'Will I find it?', context))
    assert pieces, 'nothing was yielded'
    assert all(pieces), 'skip pieces whose text is empty'


def test_ex1_the_model_hears_the_question(load, fake_model):
    exercise = load('ex1_the_fortune_teller')
    model = fake_model(FORTUNE)
    list(exercise.foretell(exercise.build_graph(), 'Will I find it?', exercise.Context(model)))
    assert model.prompts[0][-1].text == 'Will I find it?'


# ---------- Exercise 2: the herald ----------


def heard(load, fake_model):
    exercise = load('ex2_the_herald')
    context = exercise.Context(model=fake_model(HEADLINE, PROCLAMATION))
    return list(exercise.proclaim(exercise.build_graph(), 'The miller found his cat.', context))


def test_ex2_the_headline_comes_first_in_one_go(load, fake_model):
    crowd = heard(load, fake_model)
    assert crowd[0] == {'kind': 'headline', 'text': HEADLINE}
    assert [item['kind'] for item in crowd].count('headline') == 1


def test_ex2_the_proclamation_comes_word_by_word(load, fake_model):
    crowd = heard(load, fake_model)
    words = [item['text'] for item in crowd if item['kind'] == 'words']
    assert len(words) > 1, "the proclamation's pieces come from stream_mode 'messages'"
    assert ''.join(words) == PROCLAMATION


def test_ex2_the_headline_is_not_typed_out(load, fake_model):
    crowd = heard(load, fake_model)
    words = ''.join(item['text'] for item in crowd if item['kind'] == 'words')
    assert words, 'no words were yielded'
    assert HEADLINE not in words, 'only yield pieces from the proclaim_it node'


def test_ex2_nothing_empty_is_yielded(load, fake_model):
    crowd = heard(load, fake_model)
    assert crowd, 'nothing was yielded'
    assert all(item['text'] for item in crowd)
