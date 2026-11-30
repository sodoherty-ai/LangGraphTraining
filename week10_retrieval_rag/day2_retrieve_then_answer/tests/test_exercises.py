"""Tests for day 2's exercises.

These use fake models and the built-in 'words' embedder, so they're
free, need no .env, and give the same results every time.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langgraph.runtime import Runtime

from lanternfell.embeddings import WordEmbeddings


def make_retriever(documents, k=2):
    store = InMemoryVectorStore(WordEmbeddings())
    store.add_documents(documents)
    return store.as_retriever(search_kwargs={'k': k})


class ListRetriever:
    """Stands in for a retriever: always finds the same documents."""

    def __init__(self, documents):
        self.documents = documents

    def invoke(self, question):
        return self.documents


# ---------- Exercise 1: the chronicler ----------


def test_ex1_retrieve_finds_the_chronicles(load, fake_model):
    exercise = load('ex1_the_chronicler')
    context = exercise.Context(fake_model(), make_retriever(exercise.CHRONICLES))
    update = exercise.retrieve(
        {'question': 'What happened to the old bridge?'}, Runtime(context=context)
    )
    assert 'documents' in update, "return the documents under 'documents'"
    assert update['documents'][0].metadata['source'] == 'Chronicle of the Flood'


def test_ex1_sources_block(load):
    exercise = load('ex1_the_chronicler')
    documents = exercise.CHRONICLES[1:3]
    assert exercise.sources_block(documents) == (
        f'{exercise.SOURCES_RULE}\n'
        '<sources>\n'
        '[1] (Chronicle of the Flood) The great flood of the Hollow river washed away the old bridge.\n'
        '[2] (Chronicle of the Flood) After the flood, the town built a ferry instead of a new bridge.\n'
        '</sources>'
    )


def test_ex1_sources_block_with_nothing_found(load):
    exercise = load('ex1_the_chronicler')
    assert (
        exercise.sources_block([]) == f'{exercise.SOURCES_RULE}\n<sources>\nnone found\n</sources>'
    )


def test_ex1_the_model_sees_the_sources(load, fake_model):
    exercise = load('ex1_the_chronicler')
    model = fake_model('The flood washed it away [1].')
    context = exercise.Context(model, make_retriever(exercise.CHRONICLES))
    result = exercise.build_graph().invoke(
        {'question': 'What happened to the old bridge?'}, context=context
    )
    assert result['answer'] == 'The flood washed it away [1].'
    prompt = model.prompts[0][0].text
    assert '[1] (Chronicle of the Flood)' in prompt, 'the retrieved chronicles reach the prompt'


# ---------- Exercise 2: the notice board ----------


def test_ex2_cited_numbers(load):
    exercise = load('ex2_the_notice_board')
    assert exercise.cited_numbers('Yes [2], and no [1][2].') == [2, 1]
    assert exercise.cited_numbers('No idea.') == []
    assert exercise.cited_numbers('See [12].') == [12]


def ask(exercise, reply, fake_model, question='Where is the market?'):
    documents = [
        Document('The market moves to the green.', metadata={'source': 'Notice A'}),
        Document('The well is closed.', metadata={'source': 'Notice B'}),
    ]
    model = fake_model(reply)
    context = exercise.Context(model, ListRetriever(documents))
    return exercise.build_graph().invoke({'question': question}, context=context), model


def test_ex2_answer_lists_the_cited_notices(load, fake_model):
    exercise = load('ex2_the_notice_board')
    result, model = ask(exercise, 'On the green [1], but not the well [2].', fake_model)
    assert result['answer'] == 'On the green [1], but not the well [2].'
    assert result['cited'] == ['Notice A', 'Notice B']


def test_ex2_answer_skips_made_up_numbers(load, fake_model):
    exercise = load('ex2_the_notice_board')
    result, model = ask(exercise, 'On the green [3][0][1].', fake_model)
    assert result['cited'] == ['Notice A'], 'skip numbers with no notice'


def test_ex2_answer_uses_the_sources(load, fake_model):
    exercise = load('ex2_the_notice_board')
    result, model = ask(exercise, "I don't know.", fake_model)
    assert result['cited'] == []
    messages = model.prompts[0]
    assert messages[0].text.startswith(exercise.CLERK_PROMPT)
    assert '[2] (Notice B) The well is closed.' in messages[0].text
    assert messages[1].text == 'Where is the market?'
