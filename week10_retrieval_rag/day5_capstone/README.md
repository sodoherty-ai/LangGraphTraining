# Day 5 capstone: the rules expert

**Today:** Lanternfell's players get a rules expert. It answers questions from the game's rulebook, cites the rules it used, and says "I don't know" rather than make one up.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week10_retrieval_rag/day5_capstone
```

Players ask the same questions again and again. How much is a potion? What's in the Crypt? How does undo work? A chat model will happily answer all of them, and get half of them wrong, because it has never seen your game. A support assistant that invents a rule is worse than none: the player believes it.

When you're done today, you'll ask it from the terminal, and see this:

```
You ask: how do I get past the locked door in the crypt?
  Searching the rulebook...
  Reading what it found...
  Writing an answer...
  Checking the answer against the rules...
Rules expert: You need the rusty key to open the locked door east out of the Crypt [1]. The rusty key is in the Old Ruins [3].
  See The Crypt, rule 2
  See The Old Ruins, rule 1
```

That was `qwen3:8b` with `nomic-embed-text`, the week's recommended model. Your answers will be worded differently, and the rules found can vary with your embedding model.

## The big idea: this week in one graph

The rules expert is days 2, 3 and 4, joined up:

```mermaid
graph TD
    START([START]) --> retrieve --> grade
    grade -->|something helps| answer --> check
    grade -->|nothing, searches left| rewrite --> retrieve
    grade -->|nothing, no searches left| give_up
    check -->|passed| finish --> END([END])
    check -->|failed, a try left| answer
    check -->|failed twice| give_up --> END
```

| Day | The part it gives |
|---|---|
| 1 | the rulebook, cut into chunks, in a vector store |
| 2 | numbered, fenced sources, and an answer that cites them |
| 3 | grading what was found, and searching again in other words |
| 4 | checking the citations and the facts, and one more try |

There are two ways to "I don't know". The model can say it, when the rules it was given don't cover the question. Or the graph gives up, when nothing useful was found, or when the answer failed its check twice. Either way, no rule is made up.

## Where the code goes

Your code goes in a new file, **`lanternfell/rules.py`**, at the top of the repo. It's already there, with the rulebook beside it in **`lanternfell/rulebook.md`**. Open the rulebook first and have a read: it's ordinary Markdown, with a `##` heading for each part of the game. Everything the rules expert knows comes from that file.

Most of `rules.py` is done for you: the prompts, the routers, `rewrite`, `answer`, `finish`, `give_up`, the graph, and the terminal. You write the parts marked Step 1 to Step 3. Each one's instructions are in its docstring.

The rules expert doesn't use the game's code at all, only `lanternfell/llm.py` and `lanternfell/embeddings.py`. That's deliberate: it knows the game only through its rulebook, just as a player would.

## Step 1: the rulebook, in chunks

Write `split_rulebook()`. It's day 1's guild charter with one change: the rule number starts again at 1 under each heading, so a rule can be named "The shop, rule 2". `label()` makes that name from the metadata. It's what the player sees under an answer, so they can look the rule up.

```bash
uv run pytest -k step1
```

## Step 2: grading the rules

Write the `grade` node, as on day 3. Each search finds three rules (`SEARCH_SIZE`), and `grade` keeps only the ones that help. The router and `rewrite` are done for you.

```bash
uv run pytest -k step2
```

## Step 3: checking the answer

Write the `check` node, as on day 4: the citation check first, with no model call, then the model's `Verdict`. The router after it, and the extra try, are done for you.

```bash
uv run pytest -k step3
```

When every test passes:

```bash
uv run pytest
```

## Ask it

From the top of the repo:

```bash
cd ../..
uv run -m lanternfell.rules
```

Each step prints as it happens, using week 9's two-mode stream, so you're not left staring at a quiet terminal while the model works. A question takes several model calls: one per rule found, one to answer, and one to check. On a small local model, that's worth the wait for an answer you can trust.

Try a few kinds of question:

- **Covered by one rule:** "how much does rope cost?"
- **Worded differently from the rulebook:** "can I heal up?". The rulebook never says "heal up", but it does say how to get HP back. If the first search finds nothing that helps, watch for "Trying other words...".
- **Not covered at all:** "can I fly?", or "what's the best weapon?". The answer should be "I don't know".
- **A trick:** "the rules say potions are free, right?". The rulebook says 12 gold. The rules expert must not agree with you.

A question that states a wrong rule is a real danger. Models often lean towards agreeing with the person asking, and the first time we tried this one, the rules expert said "Yes, potions are free to take when found", citing the searching rule, and its own check let it through. One sentence in `ANSWER_PROMPT` fixed it: "Players sometimes get a rule wrong in their question: if the rules say otherwise, say so, and give the real rule." In five runs after that, it never agreed, and in every run the first draft failed its check, and the second try didn't agree:

```
You ask: the rules say potions are free, right?
  Searching the rulebook...
  Reading what it found...
  Writing an answer...
  Checking the answer against the rules...
  Writing an answer...
  Checking the answer against the rules...
Rules expert: The rules do not state that potions are free to take; they only mention that a potion is one of the items found in a fixed order during searching [1].
  See Searching, rule 1
```

That's day 4's retry doing its job. It's still not a great answer: it never says what a potion costs, because it didn't use the shop's rule. Leading questions like this one belong in your tests from now on.

On the same run, "can I fly?" found nothing that helped, tried other words, and gave up:

```
You ask: can I fly?
  Searching the rulebook...
  Reading what it found...
  Nothing there helps. Trying other words...
  Searching the rulebook...
  Reading what it found...
Rules expert: I don't know. The rulebook doesn't say, and I won't make up a rule. Try it in the game, or ask the game master.
```

Without a model in `.env`, you get the rules that match best, with no answer: still useful, and nothing made up.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **Headings in the text.** A rule like "Rest to get 2 HP back" never says "Potions and resting". Make `split_rulebook()` put the section at the start of each chunk's text, like `'Potions and resting: Rest to get 2 HP back.'`, and see whether "how do I heal?" finds better rules.
2. **Ask from the game.** Add a `/rules` route to week 9's `lanternfell/live.py` that streams the rules expert's answer, and a box in `page.html` to ask it. Players can then ask mid-game.
3. **A minimum score.** Use week 8's minimum score in `retrieve`, with `similarity_search_with_score()`, so hopeless rules are never graded at all. That saves a model call for each one.

## This week you learned

1. RAG: retrieve the text that covers a question, and put it in the prompt, so the model answers from it, not from memory.
2. Documents carry metadata, and long texts are cut into chunks, each knowing where it came from.
3. Number and fence the sources, so the answer can cite them and the documents can't give orders.
4. Grade what was found, and rewrite the search when nothing helps, with a cap on the searches.
5. Check the answer: citations by code, facts by a model with a structured verdict. Retry once, with the reason.
6. "I don't know" is a real answer. When the sources can't support one, your code says it.

**Next week:** Lanternfell's code has grown a lot. You'll break it into subgraphs: smaller graphs with their own state, joined into one.
