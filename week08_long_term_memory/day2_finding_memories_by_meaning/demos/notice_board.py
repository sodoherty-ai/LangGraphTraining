"""Day 2 demo: the notice board.

Run it from this day's folder:
    uv run demos/notice_board.py

The closest match isn't always a good one. This demo throws away weak
matches, and narrows a search with a filter. The numbered comments match
the lesson.
"""

from langgraph.store.memory import InMemoryStore

from lanternfell.embeddings import describe, get_embeddings, memory_index

BOARD = ('village', 'notices')
MIN_SCORE = 0.2
NOTICES = [
    ('Lost: a grey cat with one white paw. Ask at the bakery.', 'lost'),
    ('Wanted: strong arms to help mend the mill wheel.', 'work'),
    ('Lost: a silver ring, near the well.', 'lost'),
    ('Wanted: a brave guide through the Whispering Wood.', 'work'),
]


def good_matches(store: InMemoryStore, query: str, kind: str | None = None) -> list[str]:
    # 2. filter= keeps only the items whose value has these keys and values.
    #    The rest aren't ranked at all.
    filter_by = {'kind': kind} if kind else None
    results = store.search(BOARD, query=query, filter=filter_by, limit=3)

    # 1. Every search returns its closest items, even when none is close.
    #    A minimum score throws the weak ones away.
    return [f'{item.score:.2f} {item.value["text"]}' for item in results if item.score >= MIN_SCORE]


if __name__ == '__main__':
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}, keeping scores of {MIN_SCORE} or more\n')
    store = InMemoryStore(index=memory_index(embeddings))
    for number, (text, kind) in enumerate(NOTICES, start=1):
        # 3. Only 'text' is embedded (memory_index() says so), but every key
        #    is saved, so 'kind' can be used in a filter.
        store.put(BOARD, f'notice-{number}', {'text': text, 'kind': kind})

    print('Anything about a cat?', good_matches(store, 'my cat is missing'))
    print('Anything about dragons?', good_matches(store, 'dragons'))
    print('Lost things near the well:', good_matches(store, 'the well', kind='lost'))
    print('Work in the wood:', good_matches(store, 'the wood', kind='work'))
    print('Lost things in the wood:', good_matches(store, 'the wood', kind='lost'))
