# Day 1: A graph as a node

**Today:** put a whole compiled graph inside another graph, as one of its nodes.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week11_subgraphs/day1_a_graph_as_a_node
```

You'll need week 1's graphs and edges, and week 2's reducers and input schemas (`input_schema=` on `StateGraph()`). Today needs no model at all.

## Big graphs get hard to read

Lanternfell's code has grown every week. The turn graph from week 3 has thirteen nodes, the game master wraps it, the saves wrap the game master, and week 10's rules expert is a graph of its own on the side. A big graph is like a long function: it works, but nobody can hold it in their head.

The cure is the same as for a long function: break it into parts. In LangGraph, the parts are **subgraphs**. A subgraph is an ordinary compiled graph, used inside another graph. The outer one is called the **parent**.

| Day | You'll learn |
|---|---|
| 1 | a compiled graph as a node, sharing state keys with its parent |
| 2 | a subgraph with a state of its own, called from a node |
| 3 | saves and questions (`interrupt()`) inside a subgraph |
| 4 | streaming from subgraphs, and how to lay out a big project |
| 5 | the capstone: Lanternfell as one small graph of subgraphs |

Each subgraph can be built, run and tested on its own, by itself. The parent stays small, because each of its nodes is a whole job.

---

## Learn: the bakery

**Open `demos/the_bakery.py` in your editor.** On market day, the baker opens the stall, bakes, and sells. Baking is three steps of its own, so it's a graph of its own: the bakery. Run it:

```bash
uv run demos/the_bakery.py
```

```
The nodes, with the bakery opened up:
  open_stall
  sell
  bake:mix
  bake:knead
  bake:bake_loaves

open_stall: 7 sacks of flour, 3 gold in the till
  bake: mix 6 sacks of flour into 3 lumps of dough
  bake: knead 3 lumps of dough
  bake: bake 3 loaves
sell: 3 loaves for 9 gold

At the end of the day: {'flour': 1, 'loaves': 0, 'gold': 12}
  bake: mix 4 sacks of flour into 2 lumps of dough
  bake: knead 2 lumps of dough
  bake: bake 2 loaves

The bakery on its own: {'flour': 0, 'dough': 0, 'loaves': 2}
```

The numbered comments match these points:

1. **The bakery has its own state class.** `flour` and `loaves` are in the market day's state too, so they're **shared**: the bakery reads them when it starts, and the market gets their new values when it ends. `dough` is only in the bakery's state. It's the bakery's own working key.
2. **`builder.add_node('bake', build_bakery())`** adds the compiled bakery as a node. A compiled graph can be a node because it works like one: it takes a state and returns an update. From the outside, `bake` is one node, and the edges around it are ordinary edges.
3. **`get_graph(xray=True)`** opens up the subgraphs, so their nodes are listed as `bake:mix` and so on: the subgraph's name, a colon, then the node. Without `xray=True`, you'd see just `bake`.
4. **`dough` never comes back out.** When the bakery finishes, the parent takes the keys it knows, `flour` and `loaves`, and leaves the rest behind. Keys only the subgraph has stay inside it.
5. **The bakery runs on its own, too.** It's a whole graph, so you can invoke it, and test it, with no market day around it.

Adding a compiled graph as a node is the simplest way to use a subgraph. It suits a subgraph that works on the parent's own keys, or some of them.

## Learn: the double entry

Shared keys have one trap. **Open `demos/the_double_entry.py`.** The counting house keeps a `ledger`, with week 2's `operator.add` reducer, so each node returns only its new entries. The auditor is a subgraph that shares the ledger. This demo goes wrong on purpose. Run it:

```bash
uv run demos/the_double_entry.py
```

```
Without the fix:
  Opened the books.
  Sold a cart of wool for 40 gold.
  Opened the books.
  Sold a cart of wool for 40 gold.
  Audit: 50 gold counted.

With the fix:
  Opened the books.
  Sold a cart of wool for 40 gold.
  Audit: 50 gold counted.
```

1. **Without the fix**, the auditor starts with the whole ledger, adds its entry, and ends with the whole ledger. To the parent, everything a subgraph ends with is one update. So the reducer adds the whole ledger on the end again, and the first two entries appear twice.
2. **With the fix**, the auditor's ledger starts empty. It ends with just its own entry, and that's what the reducer adds.
3. **The fix is an input schema**, from week 2: `StateGraph(LedgerState, input_schema=AuditInput)`. `AuditInput` holds only `gold`, the key the auditor needs to start. A key that isn't in the input schema starts empty.

Plain keys, without a reducer, are safe: a new value just replaces the old one. A shared list with an adding reducer needs this fix. (A list of messages is safe too: the `add_messages` reducer replaces a message with the same id, instead of adding it again.)

## Do: exercise 1, the smithy

**Open `exercises/ex1_the_smithy.py`.** The forge heats, hammers and quenches, and the smithy's order book uses the forge as one step. Write `build_forge()` and `build_graph()`. The nodes are done for you.

```bash
uv run pytest -k ex1
```

The results appear in the terminal: a green dot for each test that passes, and the details of any that fail. Then run it:

```bash
uv run exercises/ex1_the_smithy.py
```

## Do: exercise 2, the town crier

**Open `exercises/ex2_the_town_crier.py`.** Run it first, before you change anything:

```bash
uv run exercises/ex2_the_town_crier.py
```

Every line written before the crier comes out twice. Fix it with an input schema, as the docstrings say.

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

1. A subgraph is an ordinary compiled graph, used inside another graph, its parent.
2. `add_node('name', compiled_graph)` adds a subgraph as a node. Keys in both states are shared: the subgraph reads them, and the parent gets their new values.
3. Keys only the subgraph has stay inside it.
4. `get_graph(xray=True)` shows the nodes inside subgraphs, named like `bake:mix`.
5. A shared list with an adding reducer comes back whole, and gets added twice. An input schema that leaves it out fixes that.
6. A subgraph is a whole graph, so you can run it, and test it, on its own.

**Tomorrow:** a subgraph whose state has nothing in common with its parent's, like week 10's rules expert.
