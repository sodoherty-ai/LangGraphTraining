"""Day 2, exercise 2: the forgetful sage.

The sage has learned a great deal, and forgotten some of it. Ask a
question, and the sage searches its memories by meaning. It only answers
from memories that are close enough, and says so when nothing is.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from uuid import uuid4

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

from lanternfell.embeddings import describe, get_embeddings, memory_index

SAGE = ('sage', 'memories')
MIN_SCORE = 0.2
MAX_RESULTS = 3
MAX_QUESTIONS = 5
NOTHING = 'I do not recall.'
LESSONS = [
    ('The old king Aldric built the Watchtower.', 'history'),
    ('The river floods every spring, when the snow melts.', 'nature'),
    ('King Aldric lost the rusty key in the Crypt.', 'history'),
    ('Wolves in the Whispering Wood fear fire.', 'nature'),
    ('The Watchtower bell has not rung for a hundred years.', 'history'),
]


def learn(store: BaseStore, text: str, topic: str) -> None:
    """Save one memory in the SAGE namespace, under a new str(uuid4()) key,
    as {'text': text, 'topic': topic}."""
    store.put(SAGE, str(uuid4()), {'text': text, 'topic': topic})


def recall(store: BaseStore, question: str, topic: str | None = None) -> list[str]:
    """Return the texts of the memories close enough to the question.

    Search the SAGE namespace with query=question and limit=MAX_RESULTS.
    If a topic is given, pass filter={'topic': topic}, so only memories
    on that topic are searched. Keep only the items whose .score is at
    least MIN_SCORE, closest first, as search() returns them."""
    filter_by = {'topic': topic} if topic else None
    results = store.search(SAGE, query=question, filter=filter_by, limit=MAX_RESULTS)
    return [item.value['text'] for item in results if item.score >= MIN_SCORE]


def answer(store: BaseStore, question: str, topic: str | None = None) -> str:
    """The sage's answer. Recall the memories for the question (and topic).
    If there are none, return NOTHING. Otherwise return 'I remember: '
    followed by the memories joined with a space."""
    memories = recall(store, question, topic)
    if not memories:
        return NOTHING

    return 'I remember: ' + ' '.join(memories)


def main() -> None:
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}')
    store = InMemoryStore(index=memory_index(embeddings))
    for text, topic in LESSONS:
        learn(store, text, topic)

    print('Ask the sage, like: Who built the Watchtower?')
    print('Press Enter on an empty line to leave.\n')
    for question_number in range(MAX_QUESTIONS):
        question = input('You ask: ').strip()
        if not question:
            break

        print(f'Sage: {answer(store, question)}\n')


if __name__ == '__main__':
    main()
