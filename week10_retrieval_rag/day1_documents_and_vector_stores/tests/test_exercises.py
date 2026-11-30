"""Tests for day 1's exercises.

These use the built-in 'words' embedder, whatever your .env says, so
they're free, need no setup, and give the same scores every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.vectorstores import InMemoryVectorStore

from lanternfell.embeddings import WordEmbeddings

# ---------- Exercise 1: the bestiary ----------


def test_ex1_every_beast_is_shelved(load):
    exercise = load('ex1_the_bestiary')
    bestiary = exercise.shelve_beasts(WordEmbeddings())
    assert isinstance(bestiary, InMemoryVectorStore)
    pages = bestiary.similarity_search('beast', k=10)
    assert sorted(page.metadata['name'] for page in pages) == sorted(exercise.BEASTS)
    texts = {page.metadata['name']: page.page_content for page in pages}
    assert texts['stone toad'] == exercise.BEASTS['stone toad'], 'the description is the text'


def test_ex1_identify_a_beast(load):
    exercise = load('ex1_the_bestiary')
    bestiary = exercise.shelve_beasts(WordEmbeddings())
    found = exercise.identify(bestiary, 'Something with glowing wings flew at my lantern.')
    assert found == ['lantern moth']


def test_ex1_identify_nothing_close(load):
    exercise = load('ex1_the_bestiary')
    bestiary = exercise.shelve_beasts(WordEmbeddings())
    assert exercise.identify(bestiary, 'I saw a dragon.') == [], 'drop scores under MIN_SCORE'


def test_ex1_identify_uses_k(load):
    exercise = load('ex1_the_bestiary')
    exercise.MIN_SCORE = 0.0
    bestiary = exercise.shelve_beasts(WordEmbeddings())
    assert len(exercise.identify(bestiary, 'a toad by the river', k=3)) == 3


# ---------- Exercise 2: the guild charter ----------


def test_ex2_one_chunk_per_paragraph(load):
    exercise = load('ex2_the_guild_charter')
    chunks = exercise.split_charter(exercise.CHARTER)
    assert len(chunks) == 6, 'six rules, and no chunks for the headings'
    assert chunks[0].page_content == 'Anyone may join the guild after two years as an apprentice.'


def test_ex2_chunks_know_their_section_and_number(load):
    exercise = load('ex2_the_guild_charter')
    chunks = exercise.split_charter(exercise.CHARTER)
    assert chunks, 'no chunks were made'
    assert [chunk.metadata for chunk in chunks[2:4]] == [
        {'section': 'Work', 'number': 3},
        {'section': 'Work', 'number': 4},
    ]


def test_ex2_a_short_text(load):
    exercise = load('ex2_the_guild_charter')
    chunks = exercise.split_charter('## Fees\n\nPay on time.\n\n\n\n## Tools\n\nBring your own.')
    assert [(chunk.page_content, chunk.metadata['section']) for chunk in chunks] == [
        ('Pay on time.', 'Fees'),
        ('Bring your own.', 'Tools'),
    ], 'skip empty paragraphs, and strip the # signs and spaces from a heading'


def test_ex2_the_retriever_finds_the_rule(load):
    exercise = load('ex2_the_guild_charter')
    chunks = exercise.split_charter(exercise.CHARTER)
    retriever = exercise.charter_retriever(chunks, WordEmbeddings())
    found = retriever.invoke('Who settles arguments?')
    assert [rule.metadata['number'] for rule in found] == [5]


def test_ex2_the_retriever_uses_k(load):
    exercise = load('ex2_the_guild_charter')
    chunks = exercise.split_charter(exercise.CHARTER)
    retriever = exercise.charter_retriever(chunks, WordEmbeddings(), k=3)
    assert len(retriever.invoke('guild')) == 3
