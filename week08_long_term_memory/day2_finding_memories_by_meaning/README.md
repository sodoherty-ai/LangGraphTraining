# Day 2: Finding memories by meaning

**Today:** a store that finds memories by what they mean, how close each match is, and how to narrow a search.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week08_long_term_memory/day2_finding_memories_by_meaning
```

Yesterday you found memories by their key. That works when you know exactly what you want, like Ada's usual order. But people don't ask in keys. They ask "where's the gold hidden?", and the memory says "the miller hides his gold under the mill". Today the store finds the memory that **means** something close to the question, even when the words differ.

## Embeddings, in one paragraph

An **embedding model** turns a piece of text into a long list of numbers. Texts that mean similar things get similar numbers, so "closest numbers" means "closest meaning". The store embeds each memory when you `put()` it, embeds your question when you search, and returns the memories whose numbers are closest. Each one comes with a **score**: the higher, the closer.

## Choosing an embedding model

Like the chat model, the embedding model is chosen in your `.env`, and `lanternfell/embeddings.py` reads it. Copy these lines from `.env.example` if your `.env` doesn't have them yet:

```
EMBEDDINGS_PROVIDER=words
EMBEDDINGS_MODEL=
```

| `EMBEDDINGS_PROVIDER` | What it is | Setup |
|---|---|---|
| `words` (the default) | built into the course. It only matches shared words, not meaning | none |
| `ollama` | `nomic-embed-text`, a real embedding model on your computer | `ollama pull nomic-embed-text` |
| `openai` | OpenAI's `text-embedding-3-small`, or your `OPENAI_BASE_URL` server | your key, as for the chat model |

Anthropic doesn't make an embedding model, so if your chat model is Claude, use `words` or `ollama` here. The two settings are separate, so any mix works.

The `words` embedder is there so everything runs with no setup, and so the tests always get the same scores. It's honest about its limits: it knows "fever" matches "fever", but not that "scared" means "afraid". The outputs below are from `words`. Switch to a real model afterwards and run the demos again, to see the difference meaning makes.

---

## Learn: search by meaning

**Open `demos/rumour_mill.py` in your editor.** The inn's rumours go into a store that searches by meaning, and then four questions are asked. Run it:

```bash
uv run demos/rumour_mill.py
```

```
Embedding with: words, built in

Where is the gold hidden?
  0.27  The miller hides his gold under the floor of the old mill.
  0.00  A wolf has been seen in the Whispering Wood after dark.
Is the wood safe at night?
  0.26  Strange lights glow in the Crypt at night.
  0.22  A wolf has been seen in the Whispering Wood after dark.
Tell me about the crypt.
  0.26  Strange lights glow in the Crypt at night.
  0.00  The miller hides his gold under the floor of the old mill.
Who is scared?
  0.00  The miller hides his gold under the floor of the old mill.
  0.00  A wolf has been seen in the Whispering Wood after dark.
```

The numbered comments match these points:

1. **`InMemoryStore(index=...)`** makes a store that embeds what you put in it. The index needs the embedding model (`'embed'`), how many numbers it makes (`'dims'`), and which keys of each dict to embed (`'fields'`). `memory_index()` in `lanternfell/embeddings.py` builds all three for you, embedding the `'text'` key.
2. **`put()` is just as yesterday.** The `'text'` is embedded as it's saved.
3. **`search(namespace, query=question)`** embeds the question too, and returns the closest items first. `limit=` still caps how many.
4. **Each result has a `.score`.** Higher means closer. Without `query=`, the score is `None`, because nothing was compared.

Look at "Who is scared?". The blacksmith is "afraid of the dark", but `words` doesn't know that scared and afraid mean the same, so every score is 0.

Now try a real embedding model. If you have Ollama, fetch the model once with `ollama pull nomic-embed-text`, then set `EMBEDDINGS_PROVIDER=ollama` in your `.env` and leave `EMBEDDINGS_MODEL` empty. (`EMBEDDINGS_MODEL` names a model, like `nomic-embed-text`, never a provider.) The first line tells you which one is running. Run the demo again:

```
Embedding with: ollama, nomic-embed-text

Where is the gold hidden?
  0.72  The miller hides his gold under the floor of the old mill.
  0.53  The blacksmith is secretly afraid of the dark.
Is the wood safe at night?
  0.67  A wolf has been seen in the Whispering Wood after dark.
  0.62  The blacksmith is secretly afraid of the dark.
Tell me about the crypt.
  0.69  Strange lights glow in the Crypt at night.
  0.43  The blacksmith is secretly afraid of the dark.
Who is scared?
  0.62  The blacksmith is secretly afraid of the dark.
  0.51  A wolf has been seen in the Whispering Wood after dark.
```

"Who is scared?" now finds the blacksmith, with no word in common: that's meaning, not matching. "Is the wood safe at night?" finds the wolf first, not just the rumour that shares "night". Notice two more things. Every score is higher, even for poor matches like the blacksmith under the gold question. And the gap between a good match and a poor one is what matters, not the number itself. That's the next lesson.

## Do: exercise 1, the herbalist

**Open `exercises/ex1_the_herbalist.py`.** Villagers describe what ails them, and the herbalist hands over the herb whose description fits best. Write `stock_shelf()`, which makes the store and puts the herbs on it, and `find_cure()`.

```bash
uv run pytest -k ex1
```

Then visit the herbalist. Describe your ailment in your own words:

```bash
uv run exercises/ex1_the_herbalist.py
```

## Learn: how close is close enough?

A search with `query=` always returns its closest items, even when none of them is close at all. Ask the rumour mill about dragons, and you'd still get two rumours back. You need to decide what counts as a match.

**Open `demos/notice_board.py` in your editor.** The village notice board has lost things and work wanted. Run it:

```bash
uv run demos/notice_board.py
```

```
Embedding with: words, built in, keeping scores of 0.2 or more

Anything about a cat? ['0.25 Lost: a grey cat with one white paw. Ask at the bakery.']
Anything about dragons? []
Lost things near the well: ['0.45 Lost: a silver ring, near the well.']
Work in the wood: ['0.41 Wanted: a brave guide through the Whispering Wood.']
Lost things in the wood: []
```

The numbered comments match these points:

1. **A minimum score** throws away weak matches, so "dragons" finds nothing instead of the closest notice. The right number depends on the embedding model: real models give higher scores to everything, so they need a higher cutoff. Try a few questions and see where good matches stop.
2. **`filter={'kind': 'lost'}`** keeps only the items whose value has that key and value. The rest aren't searched at all. That's why "lost things in the wood" finds nothing, though a notice mentions the wood: it's a job, not a lost thing.
3. **Only the `'fields'` are embedded**, but every key is saved. So `'kind'` doesn't affect the meaning, and can still be used in a filter.

Run it again with `nomic-embed-text`, and the same cutoff of 0.2 lets everything through:

```
Embedding with: ollama, nomic-embed-text, keeping scores of 0.2 or more

Anything about a cat? ['0.70 Lost: a grey cat with one white paw. Ask at the bakery.', '0.52 Lost: a silver ring, near the well.', '0.40 Wanted: a brave guide through the Whispering Wood.']
Anything about dragons? ['0.45 Wanted: a brave guide through the Whispering Wood.', '0.42 Wanted: strong arms to help mend the mill wheel.', '0.42 Lost: a silver ring, near the well.']
Lost things near the well: ['0.62 Lost: a silver ring, near the well.', '0.37 Lost: a grey cat with one white paw. Ask at the bakery.']
Work in the wood: ['0.56 Wanted: a brave guide through the Whispering Wood.', '0.53 Wanted: strong arms to help mend the mill wheel.']
Lost things in the wood: ['0.43 Lost: a silver ring, near the well.', '0.39 Lost: a grey cat with one white paw. Ask at the bakery.']
```

With this model, unrelated text still scores around 0.4, so 0.2 means nothing. Change `MIN_SCORE` at the top of the demo to `0.55` and run it again: the cat, the ring and the guide stay, and the dragons find nothing. Notice how close "work in the wood" is, though: 0.56 for the guide, 0.53 for the mill wheel. A cutoff is a rough tool, and the right one comes from trying real questions on your own model.

You can also save an item with `put(..., index=False)`, so it's never embedded. It's still there for `get()`, and a search by meaning lists it last, with a score of `None`.

## Do: exercise 2, the forgetful sage

**Open `exercises/ex2_the_forgetful_sage.py`.** The sage only answers from memories that are close enough to the question, and admits it when nothing is. Write `learn()`, `recall()` (with the minimum score, and the topic filter) and `answer()`.

```bash
uv run pytest -k ex2
```

Then ask the sage a few things, some it knows and some it doesn't:

```bash
uv run exercises/ex2_the_forgetful_sage.py
```

With `nomic-embed-text`, the sage's `MIN_SCORE` of 0.2 is too low, so it remembers something about everything. Raise it, starting around 0.55, until the sage only answers what it knows.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. An embedding model turns text into numbers, so that similar meanings get similar numbers.
2. `InMemoryStore(index={'embed': ..., 'dims': ..., 'fields': [...]})` embeds each memory as it's saved.
3. `search(namespace, query=...)` returns the closest memories first, each with a `.score`.
4. A search always returns something, so keep only scores above a cutoff that suits your model.
5. `filter=` narrows a search by the saved values, and only the `'fields'` are embedded.

**Tomorrow:** letting a model decide what's worth remembering.
