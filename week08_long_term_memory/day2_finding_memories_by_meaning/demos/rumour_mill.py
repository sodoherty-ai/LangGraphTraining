"""Day 2 demo: the rumour mill.

Run it from this day's folder:
    uv run demos/rumour_mill.py

It uses the embedding model named by EMBEDDINGS_PROVIDER in your .env.
With no setting, that's the built-in 'words' one, which needs no setup.
The numbered comments match the lesson.
"""

from langgraph.store.memory import InMemoryStore

from lanternfell.embeddings import describe, get_embeddings, memory_index

RUMOURS = ('inn', 'rumours')
HEARD = [
    'The miller hides his gold under the floor of the old mill.',
    'A wolf has been seen in the Whispering Wood after dark.',
    'The blacksmith is secretly afraid of the dark.',
    'Strange lights glow in the Crypt at night.',
    'The baker puts far too much salt in the bread.',
]
QUESTIONS = [
    'Where is the gold hidden?',
    'Is the wood safe at night?',
    'Tell me about the crypt.',
    'Who is scared?',
]

if __name__ == '__main__':
    # 1. index= tells the store to embed what you put in it. memory_index()
    #    picks the embedding model, works out its size, and embeds 'text'.
    embeddings = get_embeddings()
    print(f'Embedding with: {describe(embeddings)}\n')
    store = InMemoryStore(index=memory_index(embeddings))

    # 2. put() works as on day 1. Now the 'text' is embedded as it's saved.
    for number, rumour in enumerate(HEARD, start=1):
        store.put(RUMOURS, f'rumour-{number}', {'text': rumour})

    for question in QUESTIONS:
        print(question)
        # 3. search(query=...) embeds the question too, and returns the
        #    closest items first. limit= still caps how many.
        for item in store.search(RUMOURS, query=question, limit=2):
            # 4. Each result has a .score: higher means closer.
            print(f'  {item.score:.2f}  {item.value["text"]}')
