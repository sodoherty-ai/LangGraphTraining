# Day 4: Map-reduce over big inputs

**Today:** handle text too big for one prompt. Cut it into pieces, read every piece at the same time, put the results back in order, and go round again if they're still too long.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week13_parallelism/day4_big_inputs
```

You'll need this week's `Send` and reducers, and week 3's loops with a cap. Today's demo and exercises need a model in `.env`. The tests use fakes.

## Too big for one prompt

Every model has a limit on how much text it can read at once, called its **context window**. Long before you reach it, things get worse: a long prompt costs more, takes longer, and models tend to miss details in the middle of one. Grafholt's nightly report, on day 5, reads every game played yesterday. That's far too much for one prompt.

The answer is the map-reduce from day 2, with two more parts:

1. **Split.** Cut the input into pieces, each small enough to read well. Cut at natural breaks, like paragraphs, so no sentence is cut in half.
2. **Map.** Read every piece at the same time, with the same prompt, one `Send` each.
3. **Reduce.** Put the results back together, **in order**, since they finish in any order.
4. **Collapse.** If the results together are still too long, treat them as the new input, and go round again. Cap the rounds.

---

## Learn: the chronicle

**Open `demos/the_chronicle.py` in your editor.** The Grafholt chronicle, in `demos/chronicle.txt`, is a hundred years of history. Real limits are thousands of words, but the demo pretends a thousand characters is the most one prompt can take, so you can watch it work. Run it:

```bash
uv run demos/the_chronicle.py
```

```
The chronicle is 3220 characters long.
Round 1: summarising 4 at once.
  Together, the summaries are 1305 characters.
Round 2: summarising 2 at once.
  Together, the summaries are 609 characters.
Round 3: summarising 1 at once.
  Together, the summaries are 275 characters.

A hundred years of Grafholt:
In its first year, Aldo established Grafholt by building a waterwheel at the river bend, setting the town on a path of prosperity. A century later, the town celebrated its first harvest fair, commemorating Aldo's founding with a pie contest, a race to the old stone posts, and the communal singing of Wren the Elder's songs.
```

That was `qwen3:8b`. Four pieces, summarised at once, were still too long together, so they went round again, twice. The last round had one piece left, short enough to finish.

Notice what the final paragraph lost: it only mentions the first and the hundredth years. Every round of summarising drops a little more detail. That's the price of collapsing, and a reason to keep rounds few: make pieces as big as your model reads well, and ask for summaries that keep what you'll need at the end, like names and years.

Your summaries will be worded differently, and you may get a different number of rounds. The numbered comments match these points:

1. **`make_pieces()` cuts at paragraph breaks.** It adds paragraphs to the current piece until the next one would take it over `max_chars`, then starts a new piece. A paragraph is never cut in half: one longer than `max_chars` becomes a piece of its own. The chronicle's eleven paragraphs make four pieces.
2. **Each `Send` carries its place.** A `Piece` holds its text, its `index`, which is its place in the chronicle, and its `round`. The summaries finish in any order, and the `summaries` reducer adds them in LangGraph's order, not the chronicle's. The index is how they're put back.
3. **`in_order()` puts them back.** It keeps this round's summaries, and sorts them by index. A story told out of order is a different story. Sorting with `key=by_index` uses a small named function that returns what to sort by.
4. **`gather()` decides: finish, or go round again.** It runs once, after every summary is in, as on day 1. If the summaries together are short enough, or the rounds have run out, it sets `ready`. Otherwise it makes new pieces from the summaries, and adds one to the round. Then the **same router**, `route_pieces()`, runs again: when `ready` is set it goes to `finish`, and otherwise it sends the new pieces round again.

### Why tag each summary with its round?

The `summaries` reducer adds, and never removes. So after round 2, the list holds round 1's summaries too. That's fine: they're a record of the work. `in_order()` only reads the ones from `state['round']`. Tagging results, and choosing the ones you need, is safer than trying to clear a list that parallel branches are writing to.

### Fence the pieces

Each piece goes in `<text>` tags, with a line in the system prompt saying it's data, not instructions. You did the same for memories in week 8 and the rulebook in week 10. When you read text you didn't write, at scale, sooner or later one piece will contain something that looks like an order.

### Pieces or batches?

The chronicle is one long text, cut into pieces. Often the input is the other way round: thousands of small things, like log lines or short messages. A `Send` for each one would make thousands of model calls. Pack them into **batches** instead, say twenty at a time, and send each batch. Fewer, fuller calls cost less, and the model sees enough at once to spot what's unusual. Exercise 1 does that.

## Do: exercise 1, the guard book

**Open `exercises/ex1_the_guard_book.py`.** The guards of the North Gate write down everyone who passes. The captain wants to know about anything unusual, so a model reads the book ten entries at a time. Write `make_batches()`, then `route_batches()`, which sends each batch with its index.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_guard_book.py
```

## Do: exercise 2, the long letter

**Open `exercises/ex2_the_long_letter.py`.** Cousin Oskar has written home, at great length. It works like the demo. Write the reduce side: `in_order()`, then `gather()`.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_long_letter.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. Long prompts cost more, take longer, and lose details. Cut big inputs into pieces at natural breaks.
2. Map-reduce over a big input: split, read every piece at once with `Send`, put the results back in order, and collapse again if they're still too long, with a cap.
3. Results finish in any order. Carry an index in each `Send`, and sort by it.
4. A reducer that adds never removes. Tag each result with its round, and read only the ones you need.
5. For many small things, send batches, not one at a time.

**Tomorrow:** the capstone. Grafholt's nightly report reads every game played yesterday, at once.
