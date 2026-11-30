# Day 1: Documents and vector stores

**Today:** keep a pile of text where a program can search it by meaning, and cut a long text into pieces so a search finds the part that matters.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week10_retrieval_rag/day1_documents_and_vector_stores
```

This week builds on week 8, day 2: an **embedding model** turns text into numbers, so that texts with similar meanings get similar numbers, and a search returns the closest ones with a **score**. Your `.env` chooses the embedding model with `EMBEDDINGS_PROVIDER`, as in week 8. Today needs no chat model at all.

## Why search a pile of text?

A chat model only knows what it learned in training, and what you put in its prompt. It has never read Lanternfell's rulebook, the bakery's price list, or your company's handbook. Ask it anyway, and it often makes up an answer that sounds right.

The fix has a name: **retrieval-augmented generation**, or **RAG**. Before the model answers, a program **retrieves** the few pieces of text that cover the question, and puts them in the prompt. The model then answers from those, not from memory. This week you'll build that, one step at a time:

| Day | You'll add |
|---|---|
| 1 | a searchable pile of text |
| 2 | a graph that retrieves, then answers, citing its sources |
| 3 | grading what it found, and searching again in other words |
| 4 | checking the answer against the sources, and saying "I don't know" |
| 5 | the capstone: a rules expert for Lanternfell's players |

In week 8, the store held memories. This week it holds **documents**, the usual word for text you search.

| Word | What it means |
|---|---|
| `Document` | a piece of text (`page_content`) with `metadata`: a dict of facts about it, like where it came from |
| vector store | holds documents with their embeddings, and finds the closest ones to a question |
| `InMemoryVectorStore` | a vector store that lives in memory, made from an embedding model |
| retriever | a vector store wrapped up with one method, `invoke(question)`, that returns documents |
| chunk | one piece of a longer text, cut so each piece is about one thing |

---

## Learn: the village library

**Open `demos/the_village_library.py` in your editor.** The library holds three short documents. Run it:

```bash
uv run demos/the_village_library.py
```

With `EMBEDDINGS_PROVIDER=words`, the built-in one, it prints:

```
Embedding with: words, built in

When does the ferry run?
  0.25  Ferry timetable: The ferry crosses the Hollow river at dawn and at dusk, never at night.
  0.00  Tales of Lanternfell: The well on the green is said to grant one wish to every traveller.
How much is a loaf of bread?
  0.38  Bakery price list: A loaf of bread costs two copper coins at the bakery on Mill Lane.
  0.00  Tales of Lanternfell: The well on the green is said to grant one wish to every traveller.

The retriever, asked about wishes:
  Tales of Lanternfell: The well on the green is said to grant one wish to every traveller.
```

The numbered comments match these points:

1. **A `Document`** is the text, plus `metadata`. Here the metadata says which book each piece came from, under `'source'`. Metadata isn't searched. It travels with the text, so you can say where an answer came from. That's day 2's citations.
2. **`InMemoryVectorStore(embeddings)`** makes an empty store, and **`add_documents(books)`** embeds each one and keeps it. A real project would use a store that saves to disk or runs as a server, like Chroma or pgvector, but they all have these same methods. So everything you learn here carries over.
3. **`similarity_search_with_score(question, k=2)`** embeds the question, and returns the `k` closest documents as `(document, score)` pairs, closest first. The second result is a poor match, but a search always returns `k` results if it has them. Week 8's minimum score is how you throw the weak ones away.
4. **`as_retriever(search_kwargs={'k': 1})`** wraps the store in a **retriever**. It has one method, `invoke(question)`, which returns the documents with no scores. That's what a graph's node will call, from tomorrow.

Now switch to a real embedding model, as in week 8: `EMBEDDINGS_PROVIDER=ollama` in your `.env`. Run the demo again:

```
Embedding with: ollama, nomic-embed-text

When does the ferry run?
  0.69  Ferry timetable: The ferry crosses the Hollow river at dawn and at dusk, never at night.
  0.46  Tales of Lanternfell: The well on the green is said to grant one wish to every traveller.
How much is a loaf of bread?
  0.71  Bakery price list: A loaf of bread costs two copper coins at the bakery on Mill Lane.
  0.32  Tales of Lanternfell: The well on the green is said to grant one wish to every traveller.

The retriever, asked about wishes:
  Tales of Lanternfell: The well on the green is said to grant one wish to every traveller.
```

The scores are higher across the board, and even the wrong book gets a real score, because a real model sees that all three are about a village. The order is what counts: the right book still comes first, well ahead.

## Learn: the long scroll

A document can be too big. **Open `demos/the_long_scroll.py`.** The town's laws are written on one long scroll, with a heading for each part. Run it:

```bash
uv run demos/the_long_scroll.py
```

```
Embedding with: words, built in

When is the gate shut?
The whole scroll: 0.29, 408 characters

The scroll in 6 chunks:
  0.53  [Night] The town gate is shut at midnight, and opened again at dawn.
  0.25  [Night] Lanterns must be lit on every street until the gate opens.
```

1. **The whole scroll** is one document, so a search can only ever return all of it. The model would get every law in its prompt, for a question about one. That's slow with a big text, costs more, and gives the model more to get confused by.
2. **`split_scroll()`** cuts the scroll into **chunks**, one per paragraph. A heading isn't a chunk: it's remembered, and put in the metadata of every paragraph under it, as `'section'`. A chunk that says "Lanterns must be lit" still knows it's a law about the night.
3. **In chunks**, the closest one is the law that answers the question, with a much better score, and its section says where it came from.

How big should a chunk be? Small enough to be about one thing, big enough to make sense on its own. A paragraph is a good start for text written in paragraphs. Libraries like `langchain-text-splitters` have splitters for long text with no paragraphs, which cut by length with a little overlap. Splitting by hand keeps today simple, and shows you exactly what a splitter does.

## Do: exercise 1, the bestiary

**Open `exercises/ex1_the_bestiary.py`.** The hunters' lodge keeps a book of every beast seen around Lanternfell. A hunter says what they saw, and the bestiary names the beasts it could have been. Write `shelve_beasts()`, which fills a vector store, and `identify()`, which searches it and keeps the good matches. Each one's instructions are in its docstring.

```bash
uv run pytest -k ex1
```

The results appear in the terminal: a green dot for each test that passes, and the details of any that fail. Then run it:

```bash
uv run exercises/ex1_the_bestiary.py
```

With a real embedding model, "I saw a dragon" may find a beast too, because `MIN_SCORE` was chosen for `words`. Try raising it until the dragon finds nothing but the other two still work.

## Do: exercise 2, the guild charter

**Open `exercises/ex2_the_guild_charter.py`.** The Masons' Guild has a charter, and its members keep asking what it says. Write `split_charter()`, which cuts it into chunks with their section and a rule number, and `charter_retriever()`, which makes a retriever from them.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_guild_charter.py
```

```
Embedding with: words, built in

The charter in 6 chunks.

How much does a new member pay?
  [Joining, rule 2] A new member pays five silver coins to the guild chest.
Who settles arguments?
  [Disputes, rule 5] Arguments between members are settled by the guild master.
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. RAG means retrieving the text that covers a question, and putting it in the prompt, so the model answers from it, not from memory.
2. A `Document` is text plus metadata. The metadata isn't searched, but travels with the text, so you can say where it came from.
3. `InMemoryVectorStore` embeds documents with `add_documents()`, and `similarity_search_with_score()` finds the closest, with scores.
4. A retriever wraps a store in one method, `invoke(question)`, which returns documents.
5. Long texts are cut into chunks about one thing each, so a search returns the part that matters. Put the heading in each chunk's metadata.

**Tomorrow:** a graph that retrieves, then answers, and cites its sources.
