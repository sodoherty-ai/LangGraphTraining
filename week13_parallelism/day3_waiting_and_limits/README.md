# Day 3: Waiting for every branch, and limits

**Today:** make a node wait for every branch, even when branches take different numbers of steps, with `defer=True`. Then limit how many branches run at once, with `max_concurrency`.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week13_parallelism/day3_waiting_and_limits
```

You'll need this week's fan out, fan in and `Send`, and week 3's `Command`. Exercise 2 needs a model in `.env`. The tests use fakes.

## Branches that take longer

On day 1, every branch took one step, so the node they led to ran once, in the step after. Real branches aren't that tidy. One might need two steps, or go round a loop. Today you'll see what happens to a fan in then, and how to fix it. Then the other side of running things at once: what if there are too many?

---

## Learn: the harvest

**Open `demos/the_harvest.py` in your editor.** Grafholt brings in the harvest. The orchard and the hives take one step each. The wheat field takes two: `cut`, then `thresh`. All three lead to the `market`, which should open once, with everything. Run it:

```bash
uv run demos/the_harvest.py
```

```
Without defer:
  The market opens with: apples, honey
  The market opens with: apples, honey, wheat
With defer=True:
  The market opens with: apples, honey, wheat

Six carts, no limit: 1.0 seconds
Six carts, two at a time: 3.0 seconds
```

The numbered comments match these points:

1. **Without `defer`, the market opens twice.** In step 1, `orchard`, `hives` and `cut` run together. In step 2, the orchard's and hives' edges reach `market`, so it runs, while `thresh` runs beside it. In step 3, `thresh`'s edge reaches `market`, and it runs again. An edge into a node means "run it in the next step", not "wait for the others". On day 1 that didn't matter, because every branch finished in the same step.
2. **With `defer=True`, the market waits.** `builder.add_node('market', market, defer=True)` means: when an edge reaches this node, don't run it yet. Run it when there's nothing else left to run. So it runs once, at the end, with all three goods.
3. **`max_concurrency` limits how many run at once.** Six carts, each a `Send` to the `mill`, each taking a second. With no limit, they all run together, in about a second. With `{'max_concurrency': 2}` as the config, the second argument to `invoke()`, only two run at a time, so it takes three seconds. They still all run, in the same step. They just take turns.

### Another way to wait: a join

When you know exactly which nodes to wait for, you can list them on one edge instead:

```python
builder.add_edge(['orchard', 'hives', 'thresh'], 'market')
```

That edge reaches `market` only once every node in the list has finished. It's exact, but you have to know the list when you build the graph. `defer=True` doesn't need a list: it waits for everything still running. That suits branches you can't list in advance, like guests sent with `Send`, some of whom take an extra step.

| | Join: `add_edge([a, b, c], node)` | `defer=True` |
|---|---|---|
| Waits for | the nodes you list | everything else still to run |
| You need to know | every branch, when you build the graph | nothing |
| Watch out for | a branch you forgot to list | a `Send` made mid-run (see below) |

**One thing `defer` doesn't wait for.** LangGraph only decides the run is about to end when no edge or `Command` is waiting to start a node. A branch that goes on with a **new `Send`** isn't counted, so a deferred node can start before that `Send` runs. Send branches out once, at the start, and let each one go on with an edge or `Command(goto='node')`. That's what exercise 1 does.

## Why limit how many run at once?

`Send` makes it easy to start hundreds of branches. Each one that calls a model is a request, and too many at once causes trouble:

- **Providers have rate limits.** A paid API allows so many requests a minute. Go over, and calls fail with an error, often named 429, "too many requests".
- **Your own computer has limits.** Ollama answers a few requests at a time, depending on its settings and your memory, and queues the rest. A hundred at once just wait in that queue, and each one's timer runs while it waits.
- **Other people's servers.** A tool that fetches web pages shouldn't fetch a hundred from one site at once.

`max_concurrency` goes in the config, beside `recursion_limit`, so you choose it each time you run the graph, not when you build it. Start small, such as 2 to 4 for a local model, and raise it while things stay quick and calls don't fail.

## Do: exercise 1, the wedding

**Open `exercises/ex1_the_wedding.py`.** Guests travel to a wedding at the same time, each one sent with `Send`. Guests from across the river wait for the ferry, which brings them all over together, a step later. Write `travel()`, which returns a `Command` to the ferry or the feast. Then write `build_graph()`, so the feast starts once, with everyone.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_wedding.py
```

Try it without `defer=True` too, and watch the feast start before the ferry comes in.

## Do: exercise 2, the scriptorium

**Open `exercises/ex2_the_scriptorium.py`.** A scribe, a model, writes a blurb for each new book in the library, but there are only two desks. Write `route_books()`, and `copy_all()`, which runs the graph with a limit.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_scriptorium.py
```

The tests use a fake scribe that counts how many work at once, and checks it's never more than the desks.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. An edge into a node means "run it in the next step". When branches take different numbers of steps, a fan in runs more than once.
2. `defer=True` on `add_node()` makes a node wait until nothing else is left to run.
3. A join, `add_edge([a, b, c], node)`, waits for the nodes you list.
4. `defer` doesn't wait for a `Send` made mid-run. Let branches go on with edges or `Command(goto=...)`.
5. `{'max_concurrency': n}` in the config limits how many nodes run at once, to stay under rate limits and spare your computer.

**Tomorrow:** inputs too big for one prompt, cut into pieces, read in parallel, and put back together.
