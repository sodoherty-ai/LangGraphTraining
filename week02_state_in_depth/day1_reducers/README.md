# Day 1: Reducers

**Today:** how to tell LangGraph "for this key, add the update instead of replacing the old value".
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week02_state_in_depth/day1_reducers
```

Last week's rule 2 said an update **replaces** the old value, so to add to a list you had to build the new list yourself: `state['items'] + ['sword']`. That works, but it's easy to forget, and every node that adds to the list has to remember it. Today you'll fix that for good with a **reducer**.

---

## Learn: what a reducer is

A **reducer** is a function that tells LangGraph how to combine the old value of a key with a node's update. You attach it to a key in the state class:

```python
import operator
from typing import Annotated, TypedDict


class Bag(TypedDict, total=False):
    items: Annotated[list[str], operator.add]
```

Read `Annotated[list[str], operator.add]` as "`items` is a list of strings, **and** updates to it are combined with `operator.add`".

`Annotated` is part of Python's `typing` module. It lets you attach extra information to a type hint. Python itself ignores the extra part, but LangGraph reads it.

`operator.add` is the `+` operator written as a function. `operator.add(a_list, another_list)` does exactly what `a_list + another_list` does. So when a node returns `{'items': ['sword']}`, LangGraph now works out the new value like this:

```python
new_items = operator.add(old_items, ['sword'])   # old_items + ['sword']
```

That's all a reducer is: a function that takes **the current value** and **the update**, in that order, and returns the combined value. Keys without a reducer keep last week's behaviour, and are replaced.

### See it run

**Open `demos/reducers.py` in your editor.** It has two state classes at the top, `PlainBag` with no reducer and `Bag` with reducers, then the nodes. As last week, each section starts with a `# Section N` comment, and the block at the bottom under `if __name__ == '__main__':` runs them in order. `run()` is the same helper as last week's `state_rules.py`, except that you also pass it the state class to use.

Read each section and guess what it prints. Then run it:

```bash
uv run demos/reducers.py
```

```
Section 1: {'items': ['sword']}
Section 2: {'items': ['torch', 'rope', 'sword', 'shield'], 'gold': 0}
Section 3: {'items': ['sword'], 'gold': 0}
Section 4: {'items': ['sword'], 'gold': 15}
Section 5: {'items': ['torch', 'rope', 'torch', 'rope', 'sword'], 'gold': 0}
Section 6: {'items': ['lucky coin'], 'gold': 0}
```

Find each section in the file as you read what it shows.

**Section 1** is last week's rule 2. `PlainBag` has no reducer, so the sword replaces the torch and rope.

**Section 2** runs `find_sword` and then `find_shield` on `Bag`, which has a reducer. Each node returns only its own item, and each one is **added** to the bag. Neither node has to look at `state['items']` at all.

**Section 3** starts with an empty input, `{}`. Two things to notice:

- A key with a reducer starts out **empty** rather than missing: `[]` for a list, `0` for a number. That's why `find_sword` could add to `items` without a `KeyError`, and why `gold` shows up as `0` even though nothing touched it.
- The input you pass to `invoke()` goes through the reducer as well. It's added to the empty starting value, which is why section 2 still has its torch and rope.

**Section 4** shows a reducer on a number. `operator.add` on two ints is ordinary addition, so `pay_for_sword` returns the **change**, `{'gold': -5}`, and 20 becomes 15. Nodes that earn or spend something read nicely this way.

**Section 5** is the trap. `find_sword_the_old_way` builds the whole new list, the way you did last week, and returns `['torch', 'rope', 'sword']`. The reducer then adds **that** to the old value, so the torch and rope appear twice. On a key with a reducer, return **only what's new**.

**Section 6** is the way out when you really do want to replace a value that has a reducer. Wrap the new value in `Overwrite` (from `langgraph.types`) and LangGraph skips the reducer for that one update. You won't need this often.

## Do: exercise 1, pack your bag the reducer way

Remember last week's bag that kept losing things? **Open `exercises/ex1_pack_with_a_reducer.py`.** This time the nodes are already written the short way, returning only their new items, and the bag still loses things. Don't touch the nodes. Fix the state, following the instructions in `BagState`'s docstring.

```bash
uv run exercises/ex1_pack_with_a_reducer.py   # see the problem
uv run pytest -k ex1                          # check your fix
```

Compare your fix with last week's. Last week you changed **two nodes**. This week you changed **one line**, and any node you add later gets the same behaviour for free.

---

## Learn: which keys need a reducer?

Not every key should have one. A good rule of thumb:

| The key is... | Give it | Example |
|---|---|---|
| Something nodes **add to** over time | a reducer | a journal, a list of items found, XP earned, gold spent |
| Something nodes **set** to a new value | no reducer | a name, the current room, a summary, a mood |

A reducer also changes what a node should return. With a reducer, a node returns **the change** (`['sword']`, `-5`). Without one, it returns **the new value** (`state['items'] + ['sword']`, `state['gold'] - 5`). Section 5 showed what happens when those get mixed up.

## Do: exercise 2, double trouble

**Open `exercises/ex2_double_trouble.py`.** A short trip into a cave, with a journal and XP that both have reducers. Two of the three nodes were written the week 1 way. Run it to see the damage first:

```bash
uv run exercises/ex2_double_trouble.py
```

Fix `enter_cave()` and `leave_cave()`, following each one's docstring. `fight_bat()` is already right, so use it as your example. Then check:

```bash
uv run pytest -k ex2
```

---

## Quiz: check what stuck

Six quick questions on reducers. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A **reducer** tells LangGraph how to combine a key's current value with an update. You attach one with `Annotated[type, reducer]`.
2. `operator.add` appends lists and adds numbers.
3. A key with a reducer starts empty (`[]`, `0`), and the input to `invoke()` goes through the reducer too.
4. On a key with a reducer, a node returns **only the change**. Returning the whole new list doubles it.
5. `Overwrite(value)` replaces a value even when the key has a reducer.

**Tomorrow:** writing your own reducers, and a preview of the reducer that every chat agent uses.
