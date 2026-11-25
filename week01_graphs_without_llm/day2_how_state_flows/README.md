# Day 2: How state flows

**Today:** the five rules for what happens to the state as it passes from node to node.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week01_graphs_without_llm/day2_how_state_flows
```

Yesterday's graphs had one node, so there wasn't much to think about. Once there are several nodes, you need to know exactly how their changes combine. Almost every "why did my graph return *that*?" moment comes down to one of today's rules.

---

## Learn: the five rules

**Open `demos/state_rules.py` in your editor.** It has one small section per rule, each starting with a `# Rule N` comment. The nodes come first. Then the block at the bottom, under `if __name__ == '__main__':`, runs each rule in order, under the same `# Rule N` comments, so you can read the file straight down. Read the file from the top, and for each rule, guess what it will print before you run anything.

Then run it and compare with your guesses:

```bash
uv run demos/state_rules.py
```

```
Rule 1: {'name': 'Ada', 'level': 2}
Rule 2: {'items': ['sword']}
Rule 2 (fixed): {'items': ['torch', 'rope', 'sword']}
Rule 3: {'level': 2, 'mood': 'happy'}
Rule 4: {'name': 'Ada', 'level': 5}
Rule 4 (None): {'name': 'Ada', 'level': 5}
Rule 4 (key set to None): {'name': 'Ada', 'level': None}
Rule 5: KeyError for 'level'
```

Here's what each one shows. Keep the file open, and find each rule's section in it as you read.

### First, the run() helper

Near the top of the file there's a small helper called `run()`. Every rule uses it, so it's worth knowing what it does:

```python
run('Rule 3', level_up, cheer_if_level_two, start={'level': 1})
```

The first argument is a label. After that come the nodes. Each call to `run()` builds a **brand new graph** from those nodes, joined in that order (`START -> level_up -> cheer_if_level_two -> END`), invokes it with `start` as the input, and prints the label followed by the final state. It's the same four moves as yesterday, wrapped up so each rule only takes one line.

Because every call builds a new graph, **nothing carries over from one rule to the next**. Each rule starts fresh from its own `start` dict. State only flows between the nodes *inside* one graph.

### Rule 1: a node returns only what it changes

```python
def level_up(state):
    return {'level': state['level'] + 1}
```

Start with `{'name': 'Ada', 'level': 1}` and you end with `{'name': 'Ada', 'level': 2}`. LangGraph takes what the node returned and **merges** it into the state. Keys the node didn't mention, like `name`, are left alone.

### Rule 2: an update replaces the old value

This is the one that surprises everyone.

```python
def find_sword(state):
    return {'items': ['sword']}
```

Start with `{'items': ['torch', 'rope']}` and you end with `{'items': ['sword']}`. The torch and rope are gone.

When a node returns a value for a key, that value **replaces** whatever was there. It doesn't add to it, even for lists. LangGraph has no way of knowing you meant "add a sword" rather than "the items are now just a sword".

If you want to add to a list, build the new list yourself from the old one:

```python
def find_sword_properly(state):
    return {'items': state['items'] + ['sword']}
```

`state['items'] + ['sword']` makes a **new** list with the old items plus the sword. Use `+` rather than `.append()`. `.append()` changes the existing list in place, and that list might belong to someone else (for example, whoever called `invoke()`).

> Next week you'll learn about **reducers**, which let you tell LangGraph "for this key, always add instead of replace". For this week, build the new list yourself.

### Rule 3: each node sees the latest state

```python
run('Rule 3', level_up, cheer_if_level_two, start={'level': 1})
```

This is **one graph with two nodes**, one after the other:

```mermaid
graph LR
    START([START]) --> level_up --> cheer_if_level_two --> END([END])
```

`level_up` is the same function rule 1 used, but this is a new graph, so it doesn't remember anything from rule 1. It starts from `{'level': 1}`. `level_up` changes it to 2. Then `cheer_if_level_two` runs, and it sees `level` as **2**, not 1. Each node gets the state as it is at the moment that node runs, including every earlier node's changes.

### Rule 4: returning `{}` means "no change"

A node doesn't have to change anything. Returning an empty dict is fine, and the state carries on exactly as it was. You'll see this a lot in nodes that only change something under certain conditions.

Returning `None` does the same thing. So does a node with no `return` at all, because a Python function that doesn't return anything returns `None`.

Don't mix that up with returning a key whose value is `None`:

```python
def clear_level(state):
    return {'level': None}
```

That **is** a change. It sets `level` to `None`, and the old value is gone. In short: `{}` or `None` means "nothing changed", while `{'level': None}` means "level is now None".

### Rule 5: you only have to supply what you know

In `demos/state_rules.py`, the state class is declared like this:

```python
class PlayerState(TypedDict, total=False):
```

`total=False` means none of the keys are required. That lets you start a graph with only some of the keys filled in, and have the nodes fill in the rest. Yesterday's demo did exactly that: you passed `name`, and the node added `greeting`.

But if a node reads a key that nobody has set yet, you get a normal Python `KeyError`, just like with any dict. If a key is genuinely optional, read it with `state.get('level', 1)` to supply a default.

## Do: exercise 1, predict the output

Open `exercises/ex1_predict_the_output.py`. It has a three-node graph. **Don't run it.** Read it, work through it on paper using the five rules, and write down what you think `invoke()` will return by filling in `PREDICTION`.

Then check:

```bash
uv run pytest -k ex1
```

If you got it wrong, don't just copy the right answer from the error message. Work out *which rule* you missed. The solution file explains each step.

---

## Learn: when lists go missing

Rule 2 is easy to understand when you read it, and easy to forget when you're writing code. The usual symptom is "my list only has the last thing in it". When you see that, look for a node that returns a fresh list instead of building on `state[...]`.

## Do: exercise 2, pack your bag

Open `exercises/ex2_pack_your_bag.py`. Three nodes pack your bag for an adventure, but the bag keeps losing things. Run the file first to see the problem:

```bash
uv run exercises/ex2_pack_your_bag.py
```

Fix it, then check:

```bash
uv run pytest -k ex2
```

---

## Quiz: check what stuck

Seven quick questions on the five rules. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

Pick an answer and it tells you straight away whether you were right, and why. The answers come in a different order each time, so you can try again until you get them all. Nothing is saved or sent anywhere.

## Today you learned

1. A node returns only what it changes. Everything else is kept.
2. An update **replaces** the old value. To add to a list, build a new one from `state[...]`.
3. Each node sees the latest state.
4. `{}` means no change.
5. With `total=False`, you can start with a partial state. Reading a missing key is a `KeyError`.

**Tomorrow:** graphs with several steps, and how to watch them run one step at a time.
