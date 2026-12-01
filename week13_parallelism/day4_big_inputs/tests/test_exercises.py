"""Tests for day 4's exercises.

These use fake models, so they're free and need no .env. The model calls
run at the same time, so the fakes pick each reply by the words they're
asked about, instead of handing out replies in turn.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.types import Send

# ---------- Exercise 1: the guard book ----------


def test_ex1_make_batches(load):
    exercise = load('ex1_the_guard_book')
    entries = [f'entry {number}' for number in range(25)]
    batches = exercise.make_batches(entries, 10)
    assert [len(batch) for batch in batches] == [10, 10, 5]
    assert batches[0][0] == 'entry 0'
    assert batches[2][-1] == 'entry 24', 'keep the entries in order'


def test_ex1_make_batches_edges(load):
    exercise = load('ex1_the_guard_book')
    assert exercise.make_batches([], 10) == []
    assert exercise.make_batches(['a', 'b'], 10) == [['a', 'b']]
    assert exercise.make_batches(['a', 'b', 'c', 'd'], 2) == [['a', 'b'], ['c', 'd']]


def test_ex1_the_router(load):
    exercise = load('ex1_the_guard_book')
    entries = [f'entry {number}' for number in range(12)]
    sends = exercise.route_batches({'entries': entries})
    assert sends == [
        Send('read_batch', {'index': 0, 'entries': entries[:10]}),
        Send('read_batch', {'index': 1, 'entries': entries[10:]}),
    ], 'one Send for each batch of BATCH_SIZE, with its index from enumerate()'


def test_ex1_the_report_keeps_the_book_order(load, fake_model_for):
    exercise = load('ex1_the_guard_book')
    model = fake_model_for(
        {
            'Day 1:': 'A stranger left at midnight.',
            'Day 9:': 'An armed cart with a locked chest.',
            'Day 19:': 'nothing',
        }
    )
    result = exercise.build_graph().invoke(
        {'entries': exercise.GUARD_BOOK, 'findings': []}, context=exercise.Context(model=model)
    )
    assert len(model.prompts) == 3, '30 entries, 10 at a time, is 3 model calls'
    assert result['report'] == 'A stranger left at midnight.\nAn armed cart with a locked chest.'


# ---------- Exercise 2: the long letter ----------


def test_ex2_in_order(load):
    exercise = load('ex2_the_long_letter')
    state = {
        'round': 2,
        'summaries': [
            {'round': 1, 'index': 0, 'text': 'old'},
            {'round': 2, 'index': 1, 'text': 'second'},
            {'round': 1, 'index': 1, 'text': 'older'},
            {'round': 2, 'index': 0, 'text': 'first'},
        ],
    }
    assert exercise.in_order(state) == ['first', 'second'], (
        "keep only this round's summaries, sorted by index"
    )


def test_ex2_gather_finishes_when_short(load):
    exercise = load('ex2_the_long_letter')
    state = {'round': 1, 'summaries': [{'round': 1, 'index': 0, 'text': 'Oskar is well.'}]}
    assert exercise.gather(state) == {'ready': True}


def test_ex2_gather_goes_round_again(load):
    exercise = load('ex2_the_long_letter')
    long_text = 'x' * 300
    state = {
        'round': 1,
        'summaries': [
            {'round': 1, 'index': 1, 'text': 'b' + long_text},
            {'round': 1, 'index': 0, 'text': 'a' + long_text},
        ],
    }
    update = exercise.gather(state)
    assert update.get('round') == 2, 'too long: go round again, with the round one higher'
    expected = exercise.make_pieces([f'a{long_text}', f'b{long_text}'], exercise.PIECE_CHARS)
    assert update['pieces'] == expected, (
        'make the new pieces from the summaries, in order, with make_pieces()'
    )
    assert not update.get('ready')


def test_ex2_gather_stops_at_max_rounds(load):
    exercise = load('ex2_the_long_letter')
    state = {
        'round': exercise.MAX_ROUNDS,
        'summaries': [{'round': exercise.MAX_ROUNDS, 'index': 0, 'text': 'y' * 1000}],
    }
    assert exercise.gather(state) == {'ready': True}, (
        'at MAX_ROUNDS, finish even if the summaries are still long'
    )


def test_ex2_the_whole_letter(load, fake_model_for):
    exercise = load('ex2_the_long_letter')
    model = fake_model_for(
        {
            'eleven days': 'Oskar reached Stonebridge, and waited out a flood at Millbrook. ' * 3,
            'threw a shoe': 'His horse lost a shoe, and he taught a bard the right song. ' * 3,
            'loud and crowded': 'He found winter work with a salt trader. ' * 3,
            'Oskar reached': 'Oskar is in Stonebridge, working for a salt trader.',
            'Oskar is in Stonebridge': 'Oskar is safe, working in Stonebridge, and home in spring.',
        }
    )
    result = exercise.build_graph().invoke(
        {'text': exercise.LETTER, 'summaries': []}, context=exercise.Context(model=model)
    )
    assert result['round'] == 2, 'the first summaries are too long, so there is a second round'
    assert result['short_version'] == 'Oskar is safe, working in Stonebridge, and home in spring.'
