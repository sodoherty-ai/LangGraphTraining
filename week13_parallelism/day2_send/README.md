# Day 2: Send

**Today:** send as many branches as the data needs, decided while the graph runs, with `Send`. Then gather what they found.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week13_parallelism/day2_send
```

You'll need yesterday's fan out, fan in and reducers, and week 3's routers. Exercise 2 needs a model in `.env`, and uses week 4's structured output. The tests use fakes.

## One branch for each thing

Yesterday's feast had three branches: the cook, the baker and the brewer. You drew them when you built the graph, with an edge to each. That works when you know the branches in advance.

Often you don't. Grafholt's nightly report on day 5 reads every game played yesterday. Some days that's three games, some days three hundred. You can't draw an edge for each one. You need a branch for each **thing in a list**, decided while the graph runs.

That's what `Send` is for. A router returns a list of `Send`s, one for each thing, and each one runs a node with its own small input. They all run at the same time. This pattern has a name: **map-reduce**. The *map* does the same job to each thing, in parallel. The *reduce* combines the results.

---

## Learn: the heralds

**Open `demos/the_heralds.py` in your editor.** The mayor of Grafholt has news, and sends a herald to every village on today's list. Each ride takes a second. Run it:

```bash
uv run demos/the_heralds.py
```

```
  Ashford heard: The harvest fair opens on Saturday.
  Millbrook heard: The harvest fair opens on Saturday.
  Stonebridge heard: The harvest fair opens on Saturday.
  Wychwood heard: The harvest fair opens on Saturday.
4 villages have heard the news.
That took 1.0 seconds, for 4 rides.

With no villages: No heralds rode out today.
```

Four rides took one second, and with no villages the graph still finished cleanly. The numbered comments match these points:

1. **`route_heralds()` returns a list of `Send`s.** `Send('herald', {...})` means "run the `herald` node, with this input". There's one for each village, and they all run in the same step, at the same time, as yesterday's branches did. Another day's list could hold forty villages, and the graph wouldn't change.
2. **Each herald gets its own input.** The dict in a `Send` is the node's whole input. `herald()` takes an `Errand`, a small `TypedDict` with only the news and one village, instead of the graph's state. A herald never sees the list of villages, or the other heralds' replies. Give each branch only what it needs: it's easier to test, and with a model, a shorter prompt.
3. **The list in `add_conditional_edges()`** says where the router can go: `['herald', 'gather']`. LangGraph can't tell from a type hint which nodes a `Send` will run, so the list tells it, for checking and for drawing the graph.
4. **No villages, no heralds.** An empty list of `Send`s runs nothing, and with nothing run, nothing leads on to `gather` either. The graph would just stop, without a summary. So when there's nothing to send, `route_heralds()` returns `'gather'` instead, and `gather` says no one rode out. Always decide what an empty list should do.

Each herald returns `{'replies': [...]}`. Heralds run at the same time, and they all write `replies`, so it has a reducer, `operator.add`, as yesterday. Then the edge from `herald` to `gather` fans in: `gather` runs once, after every herald.

### What goes in a Send

| | The graph's state | A `Send`'s input |
|---|---|---|
| Who reads it | every node of the graph | one run of one node |
| What's in it | everything | only what that branch needs |
| Its type | the graph's state class | any dict, often its own `TypedDict` |
| Writes back | through reducers | the same: the node returns updates to the graph's state |

The node a `Send` runs still returns an update for the **graph's** state, like any other node. So whatever it writes needs a reducer that's safe when many branches write at once.

## Do: exercise 1, the lamplighters

**Open `exercises/ex1_the_lamplighters.py`.** At dusk, Grafholt sends a lamplighter down every street. Each street has its own number of lamps. Write `route_lamplighters()`, then add the conditional edge in `build_graph()`.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_lamplighters.py
```

## Do: exercise 2, the petitions

**Open `exercises/ex2_the_petitions.py`.** The people of Grafholt send petitions to the town council. A clerk, a model, reads each one at the same time, and says what it's about and whether it's urgent. Then the agenda puts the urgent ones first. Write `route_petitions()` and `read_petition()`.

`read_petition()` takes a `Petition`, from its `Send`, and also the runtime, with the model in its context, as in earlier weeks. A node a `Send` runs still gets the context. And if one clerk's reply doesn't fit, it falls back to a safe reading. With many branches, one bad reply should never stop the whole run.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_petitions.py
```

Your model reads the petitions at the same time, so the timer may show them all waiting together. If you use Ollama, it may answer them one or a few at a time. Day 3 is about that.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. `Send(node, input)` runs a node with its own input. A router returns a list of them, one for each thing, and they all run at the same time.
2. That's map-reduce: the same job done to each thing in parallel, then the results combined.
3. Each branch gets only what it needs, often in its own `TypedDict`, and writes back to the graph's state through a reducer.
4. `add_conditional_edges()` takes a list of the nodes the router can go to.
5. An empty list of `Send`s runs nothing. Route straight to the next node instead.

**Tomorrow:** when branches take different numbers of steps, and how to make a node wait for all of them. And how to limit how many run at once.
