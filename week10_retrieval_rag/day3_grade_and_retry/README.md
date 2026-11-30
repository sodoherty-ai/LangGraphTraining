# Day 3: Grade, rewrite and retry

**Today:** a graph that checks each document it found, throws away the ones that don't help, and searches again in other words when nothing does.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week10_retrieval_rag/day3_grade_and_retry
```

You'll need day 2's retrieve-then-answer graph, week 4's structured output (`with_structured_output()` and `include_raw=True`), and week 3's loops with a cap. Your `.env` needs a chat model for the demo.

## A search always finds something

Ask a vector store anything, and it returns its `k` closest documents, even when none of them help. Yesterday's graph handed those straight to the model, and hoped the model would notice. Today the graph checks first.

```mermaid
graph TD
    START([START]) --> retrieve --> grade
    grade -->|something helps| answer --> END([END])
    grade -->|nothing, searches left| rewrite --> retrieve
    grade -->|nothing, no searches left| give_up --> END
```

| Step | What it does |
|---|---|
| **grade** | asks the model, one document at a time, "does this help answer the question?", with structured output |
| **rewrite** | asks the model for a new search in different words, because the question's own words didn't find it |
| **give up** | after a few searches, says "I don't know", with no model call at all |

This is often called **agentic RAG**: the graph decides what to do next from what it found, instead of always running the same two steps. Some people call the grading step **corrective RAG**.

One thing never changes: the question. The rewrite goes in a separate key, `search`. Grading and answering always use what the person really asked. A rewritten search is only a way to find things.

---

## Learn: the archivist

**Open `demos/the_archivist.py` in your editor.** The town archive holds four records. Ask the archivist why the mill stopped, then ask something the archive doesn't cover, like who the king of Lanternfell is, and watch her search again in other words before she gives up. Run it:

```bash
uv run demos/the_archivist.py
```

```
Ask the archivist, like: why did the mill stop working?
Press Enter on an empty line to leave.

You ask: why did the mill stop working?
  Searching for: why did the mill stop working?
  1 of 2 records help
Archivist: The mill stopped working because the river froze during the long winter, as recorded in the weather logs [1].

You ask: who is the king of lanternfell?
  Searching for: who is the king of lanternfell?
  0 of 2 records help
  Searching for: king of lanternfell
  0 of 2 records help
  Searching for: who rules lanternfell?
  0 of 2 records help
Archivist: I don't know. Nothing in the archive covers that.

You ask:
```

That was `qwen3:8b` with `nomic-embed-text`. The mill was found on the first search, and only one of the two records helped. The king isn't in the archive at all, so the archivist tried other words twice, and after three searches she gives up. On another run, the first search for the mill may miss too, and you'll see a rewrite there as well.

Each node prints what it's doing, so you can watch the loop. Your searches will be worded differently. The numbered comments match these points:

1. **`grade`** makes a grader with `with_structured_output(Grade, include_raw=True)`, and asks about each record on its own. A small model judges one record much better than a list of them. The record is fenced in `<record>` tags, because it's data, as yesterday. If a reply isn't a `Grade`, `result['parsed']` is `None`, and the record is left out: it's safer to search again than to answer from something nobody checked.
2. **`route_after_grading`** picks one of three ways: answer if anything helped, rewrite if not and there are searches left, give up if they've run out. `searches` counts up in `retrieve`, and `MAX_SEARCHES` caps the loop, as week 3's caps did. Without it, a question the archive can't answer would loop forever.
3. **`rewrite`** asks the model for a new search, and puts it in `search`, never in `question`. If the model replies with nothing, the question is searched again, so `retrieve` always has something to search for.
4. **`give_up`** is a node of its own, and calls no model. The answer is always the same sentence, so it can't make anything up. When an answer must be right, the safest "I don't know" is the one your code writes.
5. **The loop** is one edge, `rewrite -> retrieve`.

Grading costs a model call for every document, every search. With `k=2` and three searches, that's up to six calls before the answer. That's the price of not answering from the wrong text. A faster model for grading, or a minimum score from week 8 to skip hopeless documents, are the usual ways to cut it.

## Do: exercise 1, the lost property office

**Open `exercises/ex1_the_lost_property.py`.** Ask for a blue scarf, and the ledger's closest entry might be a blue hat. Write the `grade` node, which asks the model about each entry, and keeps only the ones that could be what was lost. Its instructions are in its docstring.

```bash
uv run pytest -k ex1
```

Then try it, with a blue scarf and with something nobody handed in:

```bash
uv run exercises/ex1_the_lost_property.py
```

## Do: exercise 2, the map room

**Open `exercises/ex2_the_map_room.py`.** Travellers rarely ask in the words the cartographer's notes use: "how do I get over the water?" won't find the note about the ford. Write `route_after_grading`, which chooses between answering, rewriting and giving up, and the `rewrite` node.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_map_room.py
```

Ask how to get over the water, then ask about something no map shows, like a dragon's lair, and watch it give up after three searches.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A search always returns its closest documents, even when none of them help, so check them before answering.
2. Grade one document at a time, with structured output and `include_raw=True`. Leave out any document the model couldn't grade.
3. When nothing helps, rewrite the search in other words and retrieve again. Keep the rewrite in its own key: the question never changes.
4. Cap the searches. When they run out, a node with no model call says "I don't know".
5. Grading costs a model call per document, per search: that's the price of not answering from the wrong text.

**Tomorrow:** the documents were right, but was the answer? The graph checks the answer against its sources, and checks every citation.
