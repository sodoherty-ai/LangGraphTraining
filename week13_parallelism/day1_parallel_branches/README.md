# Day 1: Parallel branches

**Today:** run several nodes at the same time, join them up again, and choose reducers that are safe when nodes write at once.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week13_parallelism/day1_parallel_branches
```

You'll need week 2's reducers, written with `Annotated`. No model is needed today.

## Why do work in parallel?

Most of the time a model spends answering is waiting: for the network, or for your computer to work through the reply. While one call waits, another could be running. So when jobs don't depend on each other, running them at the same time saves a lot of waiting.

Almost every graph you've built so far has run one node at a time. LangGraph can run several at once, and you've seen hints of it already: week 5's `ToolNode` ran tool calls side by side, and in week 3 you met an error from two nodes setting the same key in the same step. This week is about doing that on purpose:

| Day | You'll learn |
|---|---|
| 1 | parallel branches: fan out, fan in, and reducers that are safe |
| 2 | `Send`: as many branches as the data needs, decided while the graph runs |
| 3 | nodes that wait for every branch, and limits on how many run at once |
| 4 | map-reduce over inputs too big for one prompt |
| 5 | the capstone: Grafholt's nightly report, built from every player's game at once |

---

## Learn: the feast

**Open `demos/the_feast.py` in your editor.** Grafholt is holding a feast. After `plan` counts the guests, the cook, the baker and the brewer each make their part, and each takes a second. Then the steward serves it all. Run it:

```bash
uv run demos/the_feast.py
```

```
Served: apple cider, honey bread, roast boar for 40
That took 1.0 seconds, not 3.
The brewer saw these dishes: []

The dishes, step by step:
  your input:   []
  after step 1: []
  after step 2: ['honey bread', 'apple cider', 'roast boar for 40']
  after step 3: ['honey bread', 'apple cider', 'roast boar for 40']
```

Three jobs of one second took one second. The numbered comments match these points:

1. **Fan out.** Three edges leave `plan`: to `cook`, `bake` and `brew`. LangGraph runs a graph in **steps**. In each step it runs every node that's ready, and they all run at the same time. So all three start together, in step 2. The "step by step" part of the output shows it, using `stream_mode='values'`, which gives your input and then the state after each step. All three dishes arrive in the same step.
2. **Every node in a step starts from the same state.** The brewer reads `dishes`, and sees an empty list. The cook and baker were working at the same time, and their dishes are only added once the whole step is done. So nodes in the same step can't see each other's work. If one needs another's result, it has to come in a later step.
3. **Writes at the same time need a reducer.** All three write `dishes` in the same step. Without a reducer, LangGraph wouldn't know which one to keep, so it stops with `InvalidUpdateError`, as in week 3. With `Annotated[list[str], operator.add]` from week 2, it adds the three lists together.
4. **Fan in.** An edge from each of them goes to `serve`. They all finish in step 2, so `serve` runs once, in step 3, and sees every dish.

Look at the order of the dishes in step 2. It isn't the order the edges were added (cook, bake, brew), and it isn't the order they finished, which changes from run to run. LangGraph combines the writes of a step in a fixed order of its own. Never build on that order. If order matters, sort, as `serve` does, or carry something to sort by. You'll do that on day 4.

### When does it help?

Running nodes at the same time helps when they **wait**: for a model, a web page, a database or a file. That's most of what agents do. It doesn't make heavy number crunching in Python faster, because Python runs only one piece of Python code at a time. While a node is waiting, though, the others can work.

## Learn: a reducer that's safe

A reducer is safe for parallel writes when **the order of the writes doesn't change what you end up with**. Adding numbers is safe: 3 + 5 is 5 + 3. Adding to a list is safe, as long as you don't rely on the order. Merging dicts is safe when each branch writes its own keys.

A reducer that keeps only the newest write is not. **Open `demos/the_careless_steward.py`.** The cook and the baker each make a dish, at the same time, but `dishes` has a reducer that keeps only the newest write. Run it:

```bash
uv run demos/the_careless_steward.py
```

```
Two dishes were made. The steward has: ['roast boar']
```

There's no error. One dish is quietly gone, and which one depends on LangGraph's order, not on anything you wrote. That's what makes it dangerous: with one writer, `keep_last` works, and the bug only shows once a second branch is added.

| Reducer | Safe for parallel writes? |
|---|---|
| `operator.add` on numbers | yes: the order doesn't change a sum |
| `operator.add` on lists | yes, if nothing relies on the order |
| merging dicts, when each branch writes its own keys | yes |
| keep the newest, or keep the first | no: one write is lost |
| keep the biggest | only if the biggest is really what you want |

## Do: exercise 1, the morning watch

**Open `exercises/ex1_the_morning_watch.py`.** At dawn, three scouts ride out of Grafholt at the same time, one up each road. Give `sightings` a reducer, then write `build_graph()`, with a fan out and a fan in.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it, and check the watch takes about one second, not three:

```bash
uv run exercises/ex1_the_morning_watch.py
```

## Do: exercise 2, the counting house

**Open `exercises/ex2_the_counting_house.py`.** Three clerks count the guild's chests at the same time. The graph is done, but run it first and see what goes wrong:

```bash
uv run exercises/ex2_the_counting_house.py
```

```
The counting house:
  red chest: 120
  total: 300
```

Three chests were counted, but only one is listed, and the total is just the biggest chest. Nothing raised an error. Write `merge_counts()`, then fix the two reducers in `CountingState`, so no gold is lost.

```bash
uv run pytest -k ex2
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

1. Two or more edges from one node fan out: the nodes they lead to run in the same step, at the same time.
2. An edge from each of them to one node fans in: it runs once, in the next step, and sees all their work.
3. Nodes in the same step all start from the same state, and can't see each other's writes.
4. A key written by several nodes in one step needs a reducer. A safe one gives the same result whatever the order of the writes.
5. Parallel nodes help when they wait, as model calls do.

**Tomorrow:** as many branches as the data needs, with `Send`.
