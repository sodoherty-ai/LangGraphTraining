"""Day 2, exercise 1: the herbalist.

Villagers come to the herbalist and describe what ails them, in their own
words. The herbalist searches her shelf by meaning, and hands over the
herb that fits best.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain_core.embeddings import Embeddings
from langgraph.store.memory import InMemoryStore

from lanternfell.embeddings import describe, get_embeddings, memory_index

SHELF = ('herbalist', 'shelf')
MAX_VISITORS = 5
HERBS = {
    'feverfew': 'Cools a fever and eases a hot, aching head.',
    'comfrey': 'Helps broken bones knit and heals deep bruises.',
    'chamomile': 'Calms the nerves and helps you sleep.',
    'yarrow': 'Stops the bleeding from cuts and wounds.',
    'peppermint': 'Settles an upset stomach after a heavy meal.',
}


def stock_shelf(embeddings: Embeddings) -> InMemoryStore:
    """Make a store that searches by meaning, and put every herb on it.

    Make it with InMemoryStore(index=memory_index(embeddings)). Then put
    each herb in HERBS into the SHELF namespace: the herb's name is the
    key, and the value is {'text': its description}. Return the store."""
    store = InMemoryStore(index=memory_index(embeddings))
    for herb, description in HERBS.items():
        store.put(SHELF, herb, {'text': description})

    return store


def find_cure(store: InMemoryStore, ailment: str) -> str:
    """Search the SHELF for the herb closest in meaning to the ailment, with
    query=ailment and limit=1, and return its name (the item's key)."""
    best = store.search(SHELF, query=ailment, limit=1)
    return best[0].key


def main() -> None:
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}')
    store = stock_shelf(embeddings)
    print('Tell the herbalist what ails you, like: I cannot sleep at night.')
    print('Press Enter on an empty line to leave.\n')
    for visitor in range(MAX_VISITORS):
        ailment = input('What ails you? ').strip()
        if not ailment:
            break

        print(f'Herbalist: Try some {find_cure(store, ailment)}.\n')


if __name__ == '__main__':
    main()
