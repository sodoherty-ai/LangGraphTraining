"""Day 1, exercise 1: the bestiary.

The hunters' lodge keeps a bestiary: a book of every beast seen around
Lanternfell. A hunter describes what they saw, and the bestiary names the
beasts it could have been.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from lanternfell.embeddings import describe, get_embeddings

MIN_SCORE = 0.2
BEASTS = {
    'marsh wolf': 'A grey wolf with webbed paws that hunts in the reeds of the marsh at night.',
    'lantern moth': 'A huge moth with glowing wings, drawn to lanterns and candle flames.',
    'stone toad': 'A fat toad that sits so still on river stones it is taken for a rock.',
    'hollow crow': 'A black crow that steals shiny things and mimics human voices.',
}
SIGHTINGS = [
    'Something with glowing wings flew at my lantern.',
    'A black crow took something shiny from my stall.',
    'I saw a dragon.',
]


def shelve_beasts(embeddings: Embeddings) -> InMemoryVectorStore:
    """Make an InMemoryVectorStore with the embeddings, and add one
    Document per beast in BEASTS: the description is the text, and the
    metadata is {'name': name}. Return the store."""
    bestiary = InMemoryVectorStore(embeddings)
    pages = [Document(text, metadata={'name': name}) for name, text in BEASTS.items()]
    bestiary.add_documents(pages)
    return bestiary


def identify(bestiary: InMemoryVectorStore, sighting: str, k: int = 2) -> list[str]:
    """The names of the beasts the sighting could have been, closest first.

    Search with similarity_search_with_score(sighting, k=k), and keep the
    name from the metadata of each page that scores at least MIN_SCORE.
    If none do, return an empty list."""
    results = bestiary.similarity_search_with_score(sighting, k=k)
    return [page.metadata['name'] for page, score in results if score >= MIN_SCORE]


def main() -> None:
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}\n')
    bestiary = shelve_beasts(embeddings)
    for sighting in SIGHTINGS:
        names = identify(bestiary, sighting)
        print(f'{sighting}\n  {", ".join(names) or "No beast in the bestiary fits."}')


if __name__ == '__main__':
    main()
