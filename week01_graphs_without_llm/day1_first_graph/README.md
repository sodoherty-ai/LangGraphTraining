# Day 1: Your first graph

**Today:** what LangGraph is, and how to build and run the smallest possible graph.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week01_graphs_without_llm/day1_first_graph
```

In PyCharm, you can right-click the folder and choose **Open In > Terminal**. In VS Code, right-click it and choose **Open in Integrated Terminal**.

Everything for today is in this folder:

```
README.md      this lesson
demos/         code the lesson asks you to run
exercises/     your exercises. You edit these.
tests/         the tests that check your exercises. Don't edit these.
solutions/     reference answers. Try not to peek too early.
```

Every day has the same layout.

---

## Learn: what LangGraph is for

You've probably used an AI chat assistant. You type, it answers. An **AI agent** goes further: it can decide to *do* things, like search the web, look something up in a database, or run some code, then look at the result and decide what to do next. It keeps going round that loop until the job is done.

Writing that loop in plain Python is easy at first. It gets hard when you want the agent to:

- stop and ask a human before doing something risky, then carry on hours later
- survive a crash halfway through and pick up where it left off
- do several things at the same time and combine the results
- show its progress live while it works
- let you replay exactly what it did, step by step, when something goes wrong

**LangGraph** handles all of that for you. You describe your program as a **graph**, and LangGraph runs it.

A LangGraph graph has three parts:

- **State**: the data your program is working on. Think of it as a shared notebook that every step can read and write.
- **Nodes**: the steps. Each one is a normal Python function that reads the state and says what to change.
- **Edges**: the arrows between steps. They say which node runs next.

Here's the smallest useful graph, drawn out. It has one node:

```mermaid
graph LR
    START([START]) --> make_greeting --> END([END])
```

You'll hear about **LangChain** too. It's made by the same people. LangChain is a big library of connectors to AI models and other services. LangGraph is the engine that runs your program's steps. They work well together, but LangGraph doesn't need LangChain, and this whole week uses only LangGraph.

## Learn: the code, line by line

**Open `demos/hello_graph.py` in your editor**, and keep it open next to this page. It's only about 45 lines long, and the rest of this section walks through it from top to bottom.

First, run it from your terminal to see what it does:

```bash
uv run demos/hello_graph.py
```

You'll see:

```
{'name': 'Ada', 'greeting': 'Hello, Ada!'}
```

Now go back to the file in your editor. Each part below matches a numbered comment in the file (`# 1. State`, `# 2. Nodes` and so on), so you can follow along.

### 1. The state

```python
from typing import TypedDict

class GreetingState(TypedDict):
    name: str
    greeting: str
```

A `TypedDict` is a normal Python `dict` with a list of the keys it's allowed to have, and the type of each one. At run time it's just a dict. Its job is to tell LangGraph (and your editor) which keys the state has.

This state has two keys: `name` and `greeting`.

### 2. A node

```python
def make_greeting(state: GreetingState) -> dict:
    return {'greeting': f'Hello, {state['name']}!'}
```

A node is a plain function. LangGraph calls it with the current state, which is a dict, so you read from it with `state['name']`.

The important bit is what it **returns**: a dict of **only the keys it wants to change**. This node changes `greeting`, so it returns `{'greeting': ...}`. It doesn't return `name`, because it didn't change it. LangGraph keeps everything you don't mention.

You never build or return the whole `GreetingState` yourself. LangGraph takes the dict your node returns and merges it into the state for you.

Three more things worth knowing from the start:

- **A key that hasn't been set yet isn't in the dict at all.** When `make_greeting` runs, the state it receives is just `{'name': 'Ada'}`. There's no `greeting` key yet, not even one set to `None`. So reading `state['greeting']` inside this node would raise a `KeyError`. When you're not sure a key has been set, use `state.get('greeting')`.
- **Returning a key creates it.** Once `make_greeting` returns `{'greeting': ...}`, the key exists, and every later node can read it.
- **Only keys in the state class count.** If you return a key that isn't in `GreetingState`, say a typo like `{'greting': ...}`, LangGraph quietly throws it away. **There's no error and no warning.** The same happens to unknown keys you pass into `invoke()`. So if a value you're sure you set never shows up, check the spelling against the state class first.

### 3. Building the graph

```python
from langgraph.graph import END, START, StateGraph

def build_graph() -> CompiledStateGraph:
    builder = StateGraph(GreetingState)
    builder.add_node('make_greeting', make_greeting)
    builder.add_edge(START, 'make_greeting')
    builder.add_edge('make_greeting', END)
    ...
```

The graph is built inside a function called `build_graph()`. You'll see this in every file in the course. Keeping the building inside a function means nothing happens until you ask for it, and it makes graphs easy to test and to build more than once.

- `StateGraph(GreetingState)` creates an empty graph that will use `GreetingState` as its state.
- `add_node('make_greeting', make_greeting)` adds a node. The first argument is its name, which is how you refer to it in edges. The second is the function.
- `add_edge(START, 'make_greeting')` says: when the graph starts, run `make_greeting` first. `START` is a special marker that LangGraph provides.
- `add_edge('make_greeting', END)` says: after `make_greeting`, stop. `END` is the other special marker.

### 4. Compiling

```python
    return builder.compile()
```

`builder` is only a blueprint. `compile()` checks it makes sense (for example, that every edge points at a real node) and turns it into something you can run. `build_graph()` returns that compiled graph.

### 5. Running it

```python
def main() -> None:
    graph = build_graph()
    result = graph.invoke({'name': 'Ada'})
    print(result)


if __name__ == '__main__':
    main()
```

`invoke()` runs the graph. You give it the starting state, and it gives you back the final state once the graph reaches `END`.

Notice that you only passed `name`. The node filled in `greeting`.

The last two lines are standard Python. `if __name__ == '__main__':` is only true when you run the file directly with `uv run`. When the tests import the file to check your work, it's false, so `main()` doesn't run. Files in this course that you run are laid out the same way: imports at the top, then the state, nodes and `build_graph()`, then `main()`, then these two lines at the bottom.

**That's the whole pattern.** Every graph in this course, however big, is built with these same four moves: define the state, write the nodes, add the edges, compile.

## Do: exercise 1

Open `exercises/ex1_welcome.py`. The graph is already built. Only the node's body is missing.

Make it return `'Welcome to Hollowmere, Ada!'` (for the name Ada). Then check it:

```bash
uv run pytest -k ex1
```

You're done when the **last line** of the output is green and says `2 passed`, like this:

```
======================= 2 passed, 7 deselected in 0.25s ========================
```

(`7 deselected` is the other tests for today, which `-k ex1` told pytest to skip.) If it says `failed` instead, read the `E` lines to see what your code returned and what was expected. [START_HERE.md](../../START_HERE.md#reading-a-failure) shows you how.

---

## Learn: building one from scratch

In exercise 1 the graph was already wired up for you. Next you'll do all four moves yourself. Here they are once more as a checklist:

```python
def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MyState)               # 1. a builder for your state
    builder.add_node('my_node', my_function)    # 2. add each node, with a name
    builder.add_edge(START, 'my_node')          # 3. edges: START -> ... -> END
    builder.add_edge('my_node', END)
    return builder.compile()                    # 4. compile
```

`CompiledStateGraph` is only there as a type hint, to say what the function returns. It's imported at the top of the file with `from langgraph.graph.state import CompiledStateGraph`.

## Do: exercise 2

Open `exercises/ex2_temperature.py`. Write a node that converts Celsius to Fahrenheit, and a `build_graph()` function that wires it up. The file has step-by-step instructions.

```bash
uv run pytest -k ex2
```

If you see `AttributeError: 'StateGraph' object has no attribute 'invoke'`, you forgot to call `compile()`.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

Pick an answer and it tells you straight away whether you were right, and why. The answers come in a different order each time, so you can try again until you get them all. Nothing is saved or sent anywhere.

## Today you learned

- An AI agent is a program that loops: decide, act, look at the result, decide again. LangGraph runs programs like that.
- A graph is **state** (a shared dict), **nodes** (functions) and **edges** (what runs next).
- A node returns only the keys it changes.
- You build a graph with `StateGraph`, `add_node`, `add_edge`, then `compile()` it and `invoke()` it.

**Tomorrow:** exactly what happens to the state as it passes from node to node, including one rule that surprises everyone.
