"""Tests for day 2's exercises.

These use fake models, so they're free, need no .env, and give the same
results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.runtime import Runtime

# ---------- Exercise 1: the scribe ----------


def test_ex1_the_letter_is_a_scroll(load):
    exercise = load('ex1_the_scribe')
    result = exercise.build_graph().invoke({'sender': 'Ada', 'message': 'Back soon.'})
    border = '~' * exercise.LINE_WIDTH
    assert result.get('letter') == f'{border}\nFrom Ada: Back soon.\n{border}', (
        "return {'letter': ...} with the scribe's scroll"
    )


def test_ex1_long_words_are_wrapped(load):
    exercise = load('ex1_the_scribe')
    message = 'The ferry is mended, and I will be home before the harvest festival.'
    update = exercise.write_letter({'sender': 'Wren', 'message': message})
    assert update['letter'].splitlines()[1:-1] == [
        'From Wren: The ferry is',
        'mended, and I will be home',
        'before the harvest festival.',
    ]


def test_ex1_only_the_letter_comes_back(load):
    exercise = load('ex1_the_scribe')
    update = exercise.write_letter({'sender': 'Ada', 'message': 'Back soon.'})
    assert set(update) == {'letter'}, "the scribe's own keys, like lines, stay inside her"


# ---------- Exercise 2: the fortune teller ----------


def test_ex2_the_fortune_comes_back(load, fake_model):
    exercise = load('ex2_the_fortune_teller')
    model = fake_model('The Lantern lights your way home.')
    context = exercise.FairContext(model=model)
    result = exercise.build_graph().invoke({'visitor': 'Ada', 'wish': 'a ring'}, context=context)
    assert result.get('fortune') == 'The Lantern lights your way home.'


def test_ex2_the_teller_gets_her_cards_and_the_wish(load, fake_model):
    exercise = load('ex2_the_fortune_teller')
    model = fake_model('A fortune.')
    wish = 'will I find my lost ring?'
    exercise.visit_teller(
        {'visitor': 'Ada', 'wish': wish}, Runtime(context=exercise.FairContext(model=model))
    )
    assert len(model.prompts) == 1, "pass the fair's model in her context"
    system, asked = model.prompts[0]
    card = exercise.CARDS[len(wish) % len(exercise.CARDS)]
    assert system.text == exercise.TELLER_PROMPT
    assert asked.text == f'The card: {card}\nThe visitor asks: {wish}', (
        'the wish goes in as her question, and CARDS as her cards'
    )
