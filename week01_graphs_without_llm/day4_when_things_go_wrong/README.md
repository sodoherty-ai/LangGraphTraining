# Day 4: When things go wrong

**Today:** the four mistakes everyone makes, what each one looks like, and how to draw a picture of any graph.
**Time:** about 50 minutes, plus an optional challenge.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week01_graphs_without_llm/day4_when_things_go_wrong
```

---

## Learn: four common mistakes

**Open `demos/gotchas.py` in your editor.** It builds four tiny graphs, and each one has a common mistake in it. Each has a comment saying which mistake it is (`# 1. Returning something that is not a dict` and so on). The block at the bottom, under `if __name__ == '__main__':`, builds a graph with each one and runs it, under the same numbers. Notice which mistakes need a `try`/`except` and which don't. Read through them, then run the file:

```bash
uv run demos/gotchas.py
```

You'll see what each mistake looks like when it happens:

```
--- 1. node returns a string
InvalidUpdateError: Expected dict, got done

--- 2. edge to a node that does not exist
ValueError: Found edge ending at unknown node `stpe`

--- 3. node writes a key that is not in the schema (silently dropped!)
result: {'count': 0}

--- 4. two nodes write to the same list (last write wins)
result: {'notes': ['b ran']}
```

The sections below go through the four mistakes in the same order as the file.

### Mistake 1: a node returns something that isn't a dict

```python
def returns_string(state):
    return 'done'
```

A node must return a dict (or nothing, or `{}`). LangGraph tells you straight away with an `InvalidUpdateError` when that node runs. The fix is to return `{'some_key': 'done'}`.

### Mistake 2: a typo in an edge

```python
builder.add_edge('step', 'stpe')
```

`compile()` checks every edge points at a real node, so this fails before the graph even runs, with `Found edge ending at unknown node`. This is a friendly error: it tells you the bad name.

### Mistake 3: a typo in a key name

```python
def writes_unknown_key(state):
    return {'cout': state['count'] + 1}   # meant 'count'
```

**There's no error at all.** LangGraph only keeps keys that are in the state class. `cout` isn't, so it's quietly thrown away, and `count` never changes.

You met this on day 1. It still catches people, because it holds in every case:

- even when **none** of the keys a node returns are in the state class (the node then changes nothing)
- for unknown keys you pass into `invoke()`, which never reach the nodes

This is the nastiest of the four, because nothing tells you. When a value you're sure you set is missing or unchanged, check the key's spelling against the state class first.

Day 3's `stream(..., stream_mode='updates')` helps here. A node whose keys were all dropped shows up as `{'writes_unknown_key': None}`, so you can see which node's changes went missing.

### Mistake 4: two nodes write the same list

This is rule 2 from day 2 again. Each write replaces the last one, so only the last node's list survives. It's in this list because it's the mistake you'll make most often.

### The quick reference

| You see | Likely cause |
|---|---|
| `InvalidUpdateError: Expected dict` | A node returned something other than a dict |
| `Found edge ending at unknown node` | Typo in an edge, or you forgot `add_node` |
| `Graph must have an entrypoint` | You forgot `add_edge(START, ...)` |
| `KeyError` inside a node | The node reads a key nobody has set yet |
| A value you set is missing | Typo in the key a node returns |
| A list only has the last item | A node replaced the list instead of adding to it |

## Do: exercise 1, fix the graph

Open `exercises/ex1_fix_the_graph.py`. It has all three of the first three mistakes in it. Fix them without restructuring the graph. Each fix is a small edit.

Run the file first and fix the errors one at a time. Then use the tests to catch the silent one:

```bash
uv run exercises/ex1_fix_the_graph.py
uv run pytest -k ex1
```

---

## Learn: drawing your graph

When graphs get bigger, a picture is the fastest way to check they're wired up the way you meant. Every compiled graph can draw itself.

**Open `demos/draw_graph.py` in your editor.** The top half builds a small three-step graph for making tea, the same way as the pipelines from earlier in the week. The drawing happens in the block at the bottom. Run it:

```bash
uv run demos/draw_graph.py
```

It prints a diagram in a text format called **Mermaid**, and saves it to `demos/tea_graph.md`. The important lines of the output look like this:

```
graph TD;
	__start__([<p>__start__</p>]):::first
	boil_water(boil_water)
	brew(brew)
	pour(pour)
	__end__([<p>__end__</p>]):::last
	__start__ --> boil_water;
	boil_water --> brew;
	brew --> pour;
	pour --> __end__;
```

The first block lists the nodes, and the `-->` lines are the edges. There are a few styling lines around it too, which you can ignore. To see the picture:

- open `demos/tea_graph.md` in PyCharm or VS Code and switch to the preview (both understand Mermaid)
- or push it to GitHub, which draws Mermaid in markdown files
- or paste the printed text into [mermaid.live](https://mermaid.live)

In the file, the line that does the drawing is:

```python
print(graph.get_graph().draw_mermaid())
```

`get_graph()` also gives you the graph's `.nodes` and `.edges` as data. That's how the tests in this course check that your graph has the right shape.

Make a habit of drawing your graphs. From week 3, when graphs start branching and looping, it'll save you a lot of time.

## Do: draw your own

No tests for this one. Once you've fixed the graph in exercise 1, add this line to the end of that file, inside the `if __name__ == '__main__':` block, and run the file again:

```python
print(build_graph().get_graph().draw_mermaid())
```

Check the `-->` lines go from `__start__` to `shout`, then `exclaim`, then `__end__`.

---

## Challenge (optional): build a graph from a list

Open `exercises/ex2_build_from_list.py`. Instead of writing each `add_edge` by hand, you'll write a function that builds a pipeline from a list of steps, using a loop. Real systems often build graphs from configuration like this.

There are no step-by-step instructions for this one. You have everything you need from days 1 to 3.

```bash
uv run pytest -k ex2
```

---

## Going deeper (optional reading)

You don't need this yet, but it'll make weeks 6, 7 and 13 easier.

LangGraph runs a graph in **steps**. In each step, every node that's due to run gets a snapshot of the state. Those nodes run, and then all their changes are applied together at the end of the step. Then the edges decide which nodes run in the next step. It stops when no more nodes are due.

In a straight line, that's just one node per step. But it explains three things you'll meet later:

- Nodes can run **at the same time** (in the same step), which is how you'll do parallel work in week 13.
- A node always sees a consistent snapshot of the state, never one that's half updated.
- LangGraph can **save the state between steps**. That's what makes it possible to pause a graph, resume it later, or rewind it (weeks 6 and 7).

## Quiz: check what stuck

Six quick questions on the common mistakes. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

Pick an answer and it tells you straight away whether you were right, and why. The answers come in a different order each time, so you can try again until you get them all. Nothing is saved or sent anywhere.

## Today you learned

- The four common mistakes, and which one fails silently.
- `graph.get_graph().draw_mermaid()` draws any graph.

**Tomorrow:** the capstone. You'll build the first piece of Lanternfell.
