"""Day 1, exercise 2: the guild charter.

The Masons' Guild has a long charter, in sections. Split it into chunks,
one per paragraph, so a question finds the one rule that answers it, and
says which section that rule is in.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore, VectorStoreRetriever

from lanternfell.embeddings import describe, get_embeddings

CHARTER = """# The charter of the Masons' Guild

## Joining

Anyone may join the guild after two years as an apprentice.

A new member pays five silver coins to the guild chest.

## Work

No mason may work on a feast day.

Every wall must be checked by a second mason before it is finished.

## Disputes

Arguments between members are settled by the guild master.

A member who strikes another is fined ten silver coins.
"""
QUESTIONS = ['How much does a new member pay?', 'Who settles arguments?']


def split_charter(text: str) -> list[Document]:
    """One Document per paragraph of the charter, in order.

    Split the text on blank lines ('\\n\\n') and strip each paragraph.
    Skip empty ones. A paragraph starting with '#' is a heading: don't make
    a Document for it, but remember its text (without the '#' signs and
    spaces) as the current section. Every other paragraph becomes
        Document(paragraph, metadata={'section': section, 'number': number})
    where number counts the chunks from 1."""
    chunks = []
    section = ''
    for paragraph in text.split('\n\n'):
        paragraph = paragraph.strip()
        if paragraph.startswith('#'):
            section = paragraph.lstrip('#').strip()
        elif paragraph:
            number = len(chunks) + 1
            chunks.append(Document(paragraph, metadata={'section': section, 'number': number}))

    return chunks


def charter_retriever(
    chunks: list[Document], embeddings: Embeddings, k: int = 1
) -> VectorStoreRetriever:
    """Add the chunks to a new InMemoryVectorStore with the embeddings, and
    return it as a retriever that finds k chunks:
        store.as_retriever(search_kwargs={'k': k})"""
    store = InMemoryVectorStore(embeddings)
    store.add_documents(chunks)
    return store.as_retriever(search_kwargs={'k': k})


def main() -> None:
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}\n')
    chunks = split_charter(CHARTER)
    print(f'The charter in {len(chunks)} chunks.\n')
    retriever = charter_retriever(chunks, embeddings)
    for question in QUESTIONS:
        for rule in retriever.invoke(question):
            meta = rule.metadata
            print(f'{question}\n  [{meta["section"]}, rule {meta["number"]}] {rule.page_content}')


if __name__ == '__main__':
    main()
