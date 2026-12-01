# Day 4: The Functional API

**Today:** write a durable workflow as plain Python functions, with `@entrypoint` and `@task`, instead of nodes and edges. It carries on after a crash, just like a graph. Then decide when to use which.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week14_reliability/day4_functional_api
```

You'll need yesterday's durable runs and side effects, and week 6's checkpointers. No model is needed today.

## Another way to write it

For thirteen weeks you've built graphs: a state, nodes, and edges between them. That's LangGraph's **Graph API**. LangGraph has a second way in, the **Functional API**, where a workflow is an ordinary Python function. You write `if`, `for` and function calls as usual, and two decorators add what the graph gave you:

- **`@task`** marks a function as one unit of work. When a task finishes, its result is saved, like a node's update.
- **`@entrypoint`** marks the function that runs the workflow. Give it a checkpointer, and it gets threads, saves and durable runs.

Underneath, both run on the same engine. An entrypoint has `invoke()`, `stream()` and `get_state()`, takes the same checkpointers, and works with `interrupt()`, retry policies and cache policies, all from this course.

---

## Learn: the bakery

**Open `demos/the_bakery.py` in your editor.** The baker bakes a list of loaves, all in the oven at once. On Tuesday the oven breaks on the wheat loaf. Run it:

```bash
uv run demos/the_bakery.py
```

```
Monday:
  The baker reads the day's list: rye, oat, wheat.
  3 loaves today, and 0 before on this thread.
  Out of the oven: rye loaf, oat loaf, wheat loaf (1.0s)
Tuesday:
  The baker reads the day's list: rye, oat, wheat.
  The oven breaks while baking the wheat loaf!
  The oven is mended. Carrying on...
  The baker reads the day's list: rye, oat, wheat.
  3 loaves today, and 3 before on this thread.
  Out of the oven: rye loaf, oat loaf, wheat loaf
  Into the oven today: oat, rye, wheat, wheat
```

The numbered comments match these points:

1. **`@task`** on `bake_loaf` makes it a task. A task can only run inside an entrypoint, and its result is saved when it finishes.
2. **`@entrypoint(checkpointer=InMemorySaver())`** on `bake_day` makes it the workflow. Its first parameter is the input, and you run it with `bake_day.invoke(order, config)`, with a thread in the config, as with a graph.
3. **Calling a task starts it, and gives back a future**, a promise of a result. `.result()` waits for it. Start every loaf first, then wait for them all, and they bake at the same time: three one-second loaves in one second. Call `.result()` straight away on each, and they'd bake one after another. It's week 13's fan out, with no `Send` and no reducer.
4. **`previous`** is a special parameter: what the last finished run on this thread saved. It's `None` on the first run. `entrypoint.final(value=..., save=...)` returns `value` to the caller, and saves `save` for the next run's `previous`. Here, it keeps a count of loaves across days.
5. **Carrying on works as with a graph.** `invoke(None, config)` carries on from the last save. The rye and oat loaves had finished, so their saved results were used, and only the wheat loaf went into the oven again.

Look at Tuesday again: "The baker reads the day's list" is printed twice. That line isn't in a task. When a run carries on, **the entrypoint runs again from the top**. Each task it calls that had finished hands back its saved result at once, without running. Everything else in the entrypoint really does run again.

### The rules that follow

That one fact gives the Functional API its rules:

- **Put side effects in tasks.** Paying gold, sending a message, claiming loot: a finished task isn't run again, so it happens once. In the entrypoint itself, it would happen again on every resume. A task that's interrupted part way still runs again, so yesterday's idempotency keys still apply.
- **Put slow work in tasks too**, like model calls, so a resume doesn't repeat it.
- **Keep the entrypoint steady.** On a resumed run, saved results are handed back to the tasks in the order they're called. So the entrypoint must make the same calls in the same order. Anything random or time-based that decides what to call belongs in a task, so its result is saved.
- **Return things that can be saved.** Task results and the entrypoint's input and output are saved with the run, so use plain data: strings, numbers, lists, dicts, dataclasses.

Tasks take the policies you know, such as `@task(retry_policy=RetryPolicy(max_attempts=3))`. A task with a `cache_policy` needs `@entrypoint(checkpointer=..., cache=InMemoryCache())`.

## Do: exercise 1, the smithy

**Open `exercises/ex1_the_smithy.py`.** The smith forges every blade in an order at once, then wraps them together. Make `forge()` a task, then write the entrypoint.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_smithy.py
```

```
Delivered: a fine sword, a fine dagger, a fine axe head.
3 items in 1.0 seconds.
```

As a graph, this would be a state with a reducer, a router returning `Send`s, a forge node and a wrap node, and four edges. Here it's three lines.

## Do: exercise 2, the treasure hunt

**Open `exercises/ex2_the_treasure_hunt.py`.** A treasure hunter digs at each place on a map, and hands every find to the town vault. The shovel breaks at the crypt. Write the entrypoint, so that nothing is dug twice, nothing goes to the vault twice, and a running total carries across hunts.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_treasure_hunt.py
```

```
  Dug at the old well: a silver ring.
  A silver ring goes to the vault.
  Dug at the hedge maze: nothing.
  The shovel breaks at the crypt!
  A new shovel. Carrying on...
  Dug at the crypt: a golden goblet.
  A golden goblet goes to the vault.
Found today: a silver ring, a golden goblet. Total so far: 2.
Places dug: old well, hedge maze, crypt, crypt.
In the vault: a silver ring, a golden goblet.

The next day, at the bridge:
  Dug at the bridge: a lost boot.
  A lost boot goes to the vault.
Found today: a lost boot. Total so far: 3.
In the vault: a silver ring, a golden goblet, a lost boot.
```

On the resumed run, the old well and the hedge maze weren't dug again, and the ring didn't go to the vault twice, because `dig` and `claim` are tasks that had finished. Try moving the vault line out of `claim()` and into the entrypoint, and run it again.

## Graph or functions: which to choose?

| Choose the Graph API when... | Choose the Functional API when... |
|---|---|
| You want to **see** the flow: a drawing, or Studio in week 16 | The flow is plain code: a loop, some `if`s, a few steps |
| Routing is the point: agents, loops, many branches | You're adding saves and resumes to code you already have |
| Several nodes share one state, with reducers | Data passes from call to call, like normal functions |
| You want subgraphs, or breakpoints before named nodes | You'd rather not design a state schema at all |

Drawing an entrypoint shows one box, with nothing inside it, because the flow is in your code, not in edges. That's the trade: less to write, less to see.

They mix freely. A task can run a whole graph with `graph.invoke(...)`, and a graph's node can call an entrypoint. Grafholt stays a graph, because its game master is an agent loop, and you'll want to see it in Studio. Tomorrow's battle is a graph too. But a nightly job, or a batch of fixes to old saves, is a good fit for an entrypoint.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. The Functional API writes a workflow as plain Python: `@entrypoint` for the workflow, `@task` for each unit of work.
2. Calling a task returns a future. Start several before calling `.result()`, and they run at the same time.
3. When a run carries on, the entrypoint runs again from the top, and finished tasks hand back their saved results. So side effects and slow work go in tasks, and the entrypoint must call them in the same order each time.
4. `previous` holds what the last run on the thread saved, and `entrypoint.final(value=..., save=...)` chooses what to return and what to save.
5. Use the Graph API when the flow's shape matters, and the Functional API when the flow is plain code. They mix freely.

**Tomorrow:** the capstone. The model provider goes down in the middle of a battle, and Grafholt survives anything.
