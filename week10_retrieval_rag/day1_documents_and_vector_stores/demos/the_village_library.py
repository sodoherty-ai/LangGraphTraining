"""Day 1 demo: the village library.

Run it from this day's folder:
    uv run demos/the_village_library.py

It uses the embedding model named by EMBEDDINGS_PROVIDER in your .env.
With no setting, that's the built-in 'words' one, which needs no setup.
The numbered comments match the lesson.
"""

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from lanternfell.embeddings import describe, get_embeddings

QUESTIONS = [
    'When does the ferry run?',
    'How much is a loaf of bread?',
]

if __name__ == '__main__':
    # 1. A Document is a piece of text, with metadata: facts about the text,
    #    like where it came from.
    books = [
        Document(
            'The ferry crosses the Hollow river at dawn and at dusk, never at night.',
            metadata={'source': 'Ferry timetable'},
        ),
        Document(
            'A loaf of bread costs two copper coins at the bakery on Mill Lane.',
            metadata={'source': 'Bakery price list'},
        ),
        Document(
            'The well on the green is said to grant one wish to every traveller.',
            metadata={'source': 'Tales of Lanternfell'},
        ),
    ]

    # 2. A vector store embeds each document as it's added, and finds the
    #    closest ones to a question. This one keeps them in memory.
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}\n')
    library = InMemoryVectorStore(embeddings)
    library.add_documents(books)

    for question in QUESTIONS:
        print(question)

        # 3. similarity_search_with_score() returns (document, score) pairs,
        #    closest first. k says how many.
        for book, score in library.similarity_search_with_score(question, k=2):
            print(f'  {score:.2f}  {book.metadata["source"]}: {book.page_content}')

    # 4. A retriever wraps the store in one method, invoke(question), which
    #    gives back the documents. It's what a graph's node will call.
    retriever = library.as_retriever(search_kwargs={'k': 1})
    print('\nThe retriever, asked about wishes:')
    for book in retriever.invoke('Can I make a wish?'):
        print(f'  {book.metadata["source"]}: {book.page_content}')
