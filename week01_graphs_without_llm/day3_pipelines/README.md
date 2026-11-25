# Day 3: Pipelines, and watching them run

**Today:** graphs with several steps in a row, a shortcut for building them, and how to watch a graph run step by step.
**Time:** about 60 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week01_graphs_without_llm/day3_pipelines
```

---

## Learn: a pipeline

A **pipeline** is a graph where the nodes run one after another in a straight line. Each step does one small job and hands over to the next. It's the simplest kind of multi-step graph, and you'll use it all the time.

**Open `demos/order_pipeline.py` in your editor**, and keep it open while you read this section. It works out the total for a shop order in three steps:

```mermaid
graph LR
    START([START]) --> add_up --> apply_tax --> finalise --> END([END])
```

In the file, look at the three node functions (`add_up`, `apply_tax` and `finalise`), then at `build_graph()` just below them. It's the same four moves as day 1, with more nodes and edges:

```python
builder.add_node('add_up', add_up)
builder.add_node('apply_tax', apply_tax)
builder.add_node('finalise', finalise)
builder.add_edge(START, 'add_up')
builder.add_edge('add_up', 'apply_tax')
builder.add_edge('apply_tax', 'finalise')
builder.add_edge('finalise', END)
```

Each node does one job and returns just its own result (rule 1 from yesterday). `apply_tax` can use `subtotal` because `add_up` already ran (rule 3).

Now run it:

```bash
uv run demos/order_pipeline.py
```

The first two lines it prints are the result of `invoke()`:

```
invoke() returns the final state:
  {'items': [10.0, 24.5, 3.25], 'subtotal': 37.75, 'tax': 8.68, 'total': 46.43}
```

You'll look at the rest of the output later today.

### A shortcut: add_sequence

Straight-line graphs are so common that there's a shortcut. In the demo, `build_graph_with_sequence()` builds the same graph with it. These three lines do the same as the seven above:

```python
builder.add_sequence([add_up, apply_tax, finalise])
builder.add_edge(START, 'add_up')
builder.add_edge('finalise', END)
```

`add_sequence` adds each function as a node, named after the function, and joins them in order. You still connect `START` and `END` yourself.

Use whichever is easier to read. Once graphs start branching (week 3), you'll mostly use `add_node` and `add_edge`.

## Do: exercise 1, a text pipeline

Open `exercises/ex1_text_pipeline.py`. You'll build a three-step pipeline that cleans up some text, counts it, and writes a summary. The instructions are in the file.

This time there's less hand-holding: you write the three nodes and the graph. Use the order pipeline demo as your guide.

Check each node as you go. Each test's name tells you which part it checks:

```bash
uv run pytest -k ex1
```

<details>
<summary>Hint: collapsing whitespace</summary>

`' '.join(text.split())` splits on any run of whitespace and joins the pieces with single spaces. Or use `re.sub(r'\s+', ' ', text).strip()`.
</details>

---

## Learn: watching a graph run

`invoke()` only gives you the end result. When the end result is wrong, you need to see what happened **in the middle**: which nodes ran, in what order, and what each one changed.

That's what `stream()` does. It runs the graph like `invoke()`, but hands you something after **every step**. Go back to `demos/order_pipeline.py` and scroll down to the block at the bottom, under `if __name__ == '__main__':`. This is the part that uses `stream()`:

```python
for update in graph.stream(order, stream_mode='updates'):
    print(update)
```

```
{'add_up': {'subtotal': 37.75}}
{'apply_tax': {'tax': 8.68}}
{'finalise': {'total': 46.43}}
```

With `stream_mode='updates'`, each item is a dict with **one key**, the name of the node that just ran, and the value is **what that node returned**. You can see exactly who changed what.

There's also `stream_mode='values'`, which gives you the **whole state** after each step, starting with the input:

```
{'items': [10.0, 24.5, 3.25]}
{'items': [...], 'subtotal': 37.75}
{'items': [...], 'subtotal': 37.75, 'tax': 8.68}
{'items': [...], 'subtotal': 37.75, 'tax': 8.68, 'total': 46.43}
```

One thing to watch for with `'updates'`: if a node changed nothing, its value is `None`, not `{}`. That happens when it returned `{}` or `None`, and also when every key it returned was silently dropped because of a typo (day 1). So `{'apply_tax': None}` means "apply_tax ran, but the state didn't change".

`'updates'` is the more useful one for debugging, because it tells you *who* made each change. Week 9 covers streaming properly. For now, think of `stream(..., stream_mode='updates')` as your `print()` debugger for graphs.

## Do: exercise 2, watch it run

Open `exercises/ex2_watch_it_run.py`. You'll write two little helpers built on `stream()`: one that lists the nodes in the order they ran, and one that shows what a given node changed.

```bash
uv run pytest -k ex2
```

Before writing any code, look at what `stream()` gives you in a Python shell. Start one from this day's folder:

```bash
uv run python
```

Then type these lines after the `>>>` prompt. The first one loads `build_graph()` from the demo you opened earlier:

```python
>>> from demos.order_pipeline import build_graph
>>> graph = build_graph()
>>> for update in graph.stream({'items': [1.0]}, stream_mode='updates'):
...     print(update)
...
{'add_up': {'subtotal': 1.0}}
{'apply_tax': {'tax': 0.23}}
{'finalise': {'total': 1.23}}
```

Press Enter on the empty `...` line to run the loop. Type `exit()` to leave the shell.

---

## Quiz: check what stuck

Seven quick questions on pipelines and streaming. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

Pick an answer and it tells you straight away whether you were right, and why. The answers come in a different order each time, so you can try again until you get them all. Nothing is saved or sent anywhere.

## Today you learned

- A pipeline is a straight line of nodes, each doing one job.
- `add_sequence([...])` is a shortcut for building one.
- `invoke()` gives you the final state. `stream()` gives you every step.
- `stream_mode='updates'` shows what each node returned. `stream_mode='values'` shows the full state after each step.

**Tomorrow:** what it looks like when things go wrong, and how to draw your graphs.
