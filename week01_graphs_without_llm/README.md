# Week 1: Graphs without an LLM

This week has no AI in it at all. That's on purpose.

LangGraph is a library for building state machines that happen to be very good at running LLM agents. If you learn it with an LLM in the loop from day one, every bug looks like "the model did something weird". Learn the machine first, with plain functions whose output you can predict, and the LLM weeks become much easier.

By the end of the week you'll be able to:

- explain what LangGraph is for, and how it relates to LangChain
- build a graph from state, nodes and edges, then compile and run it
- predict exactly what a graph returns, including the surprising cases
- watch a graph run step by step, and draw it
- build Helpdesk v0.1, a ticket triage pipeline

## Suggested schedule

| Day | What | Time |
|---|---|---|
| 1 | Read sections 1 to 4, run demos 1 and 2 | 45 min |
| 2 | Read sections 5 to 8, run demos 3 and 4 | 45 min |
| 3 | Exercises 1 to 4 | 1.5 hours |
| 4 and 5 | Capstone | 2 hours |

---

## 1. What LangGraph is

An LLM agent is a loop: the model decides on an action, something runs it, the result goes back to the model, and so on until it's done. Writing that loop yourself is easy. Writing it so that it can

- pause for a human to approve a step, then carry on hours later
- survive a crash halfway through and resume where it stopped
- run several steps in parallel and merge their results safely
- stream progress to a UI while it works
- be inspected, replayed and debugged after the fact

is much harder. LangGraph gives you those things. You describe your process as a **graph**: a shared **state**, **nodes** that read and update it, and **edges** that say what runs next. LangGraph runs it.

**LangGraph vs LangChain.** They're made by the same company and get mixed up a lot.

- **LangChain** is a library of integrations: chat models for every provider, tools, retrievers and so on. It also has a high-level `create_agent` function, which is built on LangGraph.
- **LangGraph** is the low-level runtime: state, nodes, edges, persistence, interrupts, streaming. It does not need LangChain. This whole week uses only `langgraph`.

From week 4 we'll use LangChain's chat model integrations, because they give one interface over Claude, OpenAI and Ollama. The orchestration is always LangGraph.

## 2. Setup

The repo is a uv project. From the repo root:

```bash
uv sync                      # installs langgraph and pytest
uv run python week01_graphs_without_llm/demos/d01_hello_graph.py
```

Running tests:

```bash
uv run pytest week01_graphs_without_llm              # tests YOUR exercises and capstone
uv run pytest week01_graphs_without_llm -k ex01      # just one exercise
uv run pytest week01_graphs_without_llm --solutions  # same tests against the reference answers
```

When you start, every exercise test fails. That's expected. Your job this week is to turn them green.

In PyCharm, set the project interpreter to `.venv` (uv creates it) and the default test runner to pytest. You can then run any demo or test with the green arrow.

## 3. The three building blocks

Open `demos/d01_hello_graph.py`. Here's the whole thing:

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph

class GreetingState(TypedDict):
    name: str
    greeting: str

def make_greeting(state: GreetingState) -> dict:
    return {"greeting": f"Hello, {state['name']}!"}

builder = StateGraph(GreetingState)
builder.add_node("make_greeting", make_greeting)
builder.add_edge(START, "make_greeting")
builder.add_edge("make_greeting", END)
graph = builder.compile()

graph.invoke({"name": "Simon"})
# {'name': 'Simon', 'greeting': 'Hello, Simon!'}
```

**State** is the data the graph works on. Here it's a `TypedDict`. Week 2 covers Pydantic and dataclasses too. The state class is a schema: it tells LangGraph which keys exist.

**Nodes** are plain functions. A node takes the current state and returns a dict of **only the keys it wants to change**. `make_greeting` doesn't return `name`, because it didn't change it.

**Edges** say what runs after what. `START` and `END` are special markers for where the graph begins and finishes. Every graph needs at least one edge from `START`.

`StateGraph` is a **builder**. You add nodes and edges to it, then call `compile()`, which checks the structure and returns a `CompiledStateGraph`. That's the thing you run. Think of the builder as a blueprint and the compiled graph as the building.

## 4. How state flows

These rules explain almost every "why did it return that?" moment. Read them twice.

1. **A node returns an update, not a new state.** LangGraph merges the update into the current state. Keys you don't return are left alone.
2. **By default, an update replaces the old value.** If a node returns `{"notes": ["b"]}`, then `notes` is now `["b"]`, whatever it was before. It does not append. Week 2 introduces reducers, which let you change this per key, for example to append to a list.
3. **Each node sees the latest state.** If node A changes `value` from 3 to 6, node B receives 6.
4. **Returning `{}` means "no change".** That's fine and common.
5. **Input can be partial.** With `TypedDict, total=False`, callers don't have to supply every key up front. But if a node reads a key nobody has set yet, you get a plain `KeyError`, exactly as with any dict.

Rule 2 catches everyone at least once. Exercise 3 is built around it.

## 5. Running a graph: invoke and stream

Open `demos/d02_linear_pipeline.py` and run it. It's a three-step order calculation: add up the items, apply tax, and work out the total.

`invoke()` runs the graph to the end and returns the final state:

```python
graph.invoke({"items": [10.0, 24.5, 3.25]})
# {'items': [...], 'subtotal': 37.75, 'tax': 8.68, 'total': 46.43}
```

`stream()` runs the same graph but gives you something after each step. The `stream_mode` decides what:

```python
for update in graph.stream(order, stream_mode="updates"):
    print(update)
# {'add_up': {'subtotal': 37.75}}
# {'apply_tax': {'tax': 8.68}}
# {'finalise': {'total': 46.43}}
```

- `"updates"`: what each node returned, keyed by node name. This is the best debugging view, because you see exactly who changed what.
- `"values"`: the full state after each step, starting with the input.

There are more modes, and streaming gets a whole week (week 9). For now, `stream_mode="updates"` is your `print()` debugger.

A compiled graph also has `batch()`, `ainvoke()` and `astream()`. It implements LangChain's Runnable interface, so it slots into anything that expects one.

## 6. add_sequence

Straight-line pipelines are common, so there's a shortcut:

```python
builder.add_sequence([add_up, apply_tax, finalise])
builder.add_edge(START, "add_up")
builder.add_edge("finalise", END)
```

This adds the three nodes, named after their functions, plus the edges between them. You still connect `START` and `END` yourself. Use it when it reads better. Explicit `add_node` and `add_edge` calls are clearer once a graph starts branching (week 3).

## 7. Drawing a graph

Every compiled graph can describe itself:

```python
print(graph.get_graph().draw_mermaid())
```

That prints a Mermaid diagram. Paste it into [mermaid.live](https://mermaid.live), or into a fenced `mermaid` block in any markdown file. PyCharm and GitHub both render those. Demo 3 writes one to `demos/order_pipeline.md` so you can open it in PyCharm.

`get_graph()` also gives you `.nodes` and `.edges`, which the tests in this course use to check the shape of your graphs.

Drawing gets much more useful once graphs branch and loop. Get in the habit now.

## 8. Mistakes everyone makes

Run `demos/d04_gotchas.py`. It shows four mistakes and what each one looks like:

| Mistake | What happens |
|---|---|
| A node returns something that isn't a dict | `InvalidUpdateError: Expected dict, got ...` when that node runs |
| An edge points to a node name that doesn't exist | `ValueError: Found edge ending at unknown node` at `compile()` |
| A node returns a key that isn't in the state schema | **Nothing.** The key is silently dropped. |
| Two nodes write to the same list key | The last write wins. Nothing is appended. |

The third one is the nastiest, because nothing tells you. If a value you're sure you set is missing from the output, check the key's spelling against the state class first.

## 9. Under the hood (optional, but useful later)

You don't need this to do the exercises. It'll make weeks 6, 7 and 13 easier, though.

LangGraph's runtime is based on Google's Pregel model. Each state key is a **channel**. The graph runs in **steps** (called supersteps). In each step, every node that's due to run gets a read-only snapshot of the state. Those nodes run (in parallel, if there's more than one), and then all their updates are applied together at the end of the step. Then the edges decide which nodes run in the next step. It stops when no more nodes are due.

In a straight line like this week's graphs, that's just "one node per step". But it explains three things you'll meet later:

- why two nodes running in parallel and writing the same key is an error unless that key has a reducer (week 2 and week 13)
- why a node always sees a consistent snapshot, never a half-updated state
- where checkpoints come from: LangGraph can save the state between steps, which is what makes pause, resume and time travel possible (weeks 6 and 7)

## 10. Exercises

All in `exercises/`. Each file's docstring has the full brief. Tests are in `tests/`.

| # | File | What you practise |
|---|---|---|
| 1 | `ex01_text_pipeline.py` | Building a three-node graph from scratch |
| 2 | `ex02_fix_the_graph.py` | Spotting the mistakes from section 8 |
| 3 | `ex03_predict_the_output.py` | Predicting a graph's output by reading it (no running it first) |
| 4 | `ex04_build_from_list.py` | Building a graph in a loop, from data |

Reference answers are in `solutions/`. Try each one properly before you look.

## 11. Capstone

See [capstone.md](capstone.md). You'll build Helpdesk v0.1 in `helpdesk/triage.py`.

## Recap

- A graph is state + nodes + edges. Build it with `StateGraph`, then `compile()` it.
- Nodes are functions that return a partial update.
- Updates replace values by default. They don't append.
- `invoke()` gives you the final state. `stream(stream_mode="updates")` shows each step.
- Unknown keys are silently dropped. Check spelling first.
- `get_graph().draw_mermaid()` draws any graph.

**Next week:** state in depth. Reducers fix the "last write wins" problem, `add_messages` handles chat history, and input and output schemas control what callers see. Helpdesk gets a message history and an audit trail.
