# Week 8: Long-term memory

Since week 6, a checkpointer has remembered each thread: every save slot, every conversation. But a new thread always starts empty. This week the graph gets a second kind of memory, a **store**, that every thread shares. A regular can walk into the inn on any day, in any conversation, and be known. You'll search memories by meaning, let a model choose what's worth remembering, and keep long conversations short enough for the model to read.

By the end of the week, Lanternfell's innkeeper remembers your hero across every save slot, and the game master keeps the story so far.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Remembering across threads](day1_remembering_across_threads/README.md) | Keep the inn's guestbook, then remember two travellers' usual orders | 40 min |
| 2 | [Finding memories by meaning](day2_finding_memories_by_meaning/README.md) | Match ailments to an herbalist's cures, then teach a sage to admit what it doesn't know | 40 min |
| 3 | [Choosing what to remember](day3_choosing_what_to_remember/README.md) | Keep a tailor's customer cards, then give a quartermaster a notebook | 50 min |
| 4 | [Long conversations](day4_long_conversations/README.md) | Give the village gossip a short memory, then keep a ferry captain's log | 45 min |
| 5 | [Capstone: characters who remember you](day5_capstone/README.md) | Lanternfell remembers your hero in every save, and never loses the plot | 1 hour |

## By the end of the week you'll be able to

- save and find memories in a store, with namespaces that keep each person's apart
- use a store from inside nodes and tools, alongside a checkpointer
- search memories by meaning with an embedding model, and keep only the good matches
- let a model choose what to remember, with a memory node or memory tools
- trim a long conversation, or summarise it and remove the old messages

## Before you start

You should have finished [week 7](../week07_human_in_the_loop/README.md). This week's capstone builds on the week 7 game, which builds on weeks 5 and 6, so those capstones' tests should pass.

Days 1 and 2, and the first demo of day 4, don't use a chat model, so they run instantly. Day 3, the rest of day 4 and the capstone use your model when you run the demos or play. The tests use fake models, as always.

Day 2 also needs an **embedding model**. Add these two lines to your `.env` (they're in `.env.example` too). The built-in `words` one needs no setup, and day 2 explains the others:

```
EMBEDDINGS_PROVIDER=words
EMBEDDINGS_MODEL=
```

This week adds one package, NumPy, which the store uses to compare embeddings quickly. From the top of the repo, install it and check everything works:

```bash
uv sync
uv run pytest week08_long_term_memory --solutions
```

The last line of the output should say `68 passed`. Then start with [day 1](day1_remembering_across_threads/README.md).
