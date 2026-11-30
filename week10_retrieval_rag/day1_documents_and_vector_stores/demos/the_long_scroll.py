"""Day 1 demo: the long scroll.

Run it from this day's folder:
    uv run demos/the_long_scroll.py

The town's laws are written on one long scroll. Searching the whole
scroll as one document finds it every time, which is no help. Split into
chunks, the search finds the one law that answers the question. The
numbered comments match the lesson.
"""

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from lanternfell.embeddings import describe, get_embeddings

SCROLL = """# The laws of Lanternfell

## Market

Stalls open at the first bell and close at sunset.

No trader may sell bread after the evening bell.

## Night

The town gate is shut at midnight, and opened again at dawn.

Lanterns must be lit on every street until the gate opens.

## Animals

Goats may graze on the green, but never on the graves.

Any dog that bites a guard is banished to the far side of the river.
"""
QUESTION = 'When is the gate shut?'


def split_scroll(text: str) -> list[Document]:
    """Split the scroll into one Document per paragraph, each knowing its section."""
    chunks = []
    section = ''
    for paragraph in text.split('\n\n'):
        paragraph = paragraph.strip()

        # 2. A heading isn't a chunk of its own. It's remembered, and every
        #    paragraph under it gets it in its metadata.
        if paragraph.startswith('#'):
            section = paragraph.lstrip('#').strip()
        elif paragraph:
            chunks.append(Document(paragraph, metadata={'section': section}))

    return chunks


if __name__ == '__main__':
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}\n')

    # 1. The whole scroll as one document: the search can only ever return
    #    all of it, however small the question.
    whole = InMemoryVectorStore(embeddings)
    whole.add_documents([Document(SCROLL, metadata={'section': 'everything'})])
    scroll, score = whole.similarity_search_with_score(QUESTION, k=1)[0]
    print(f'{QUESTION}\nThe whole scroll: {score:.2f}, {len(scroll.page_content)} characters\n')

    # 3. In chunks: the closest chunk is the law that answers the question,
    #    and its metadata says where it came from.
    chunks = split_scroll(SCROLL)
    print(f'The scroll in {len(chunks)} chunks:')
    library = InMemoryVectorStore(embeddings)
    library.add_documents(chunks)
    for law, score in library.similarity_search_with_score(QUESTION, k=2):
        print(f'  {score:.2f}  [{law.metadata["section"]}] {law.page_content}')
