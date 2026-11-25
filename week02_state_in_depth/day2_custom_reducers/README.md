# Day 2: Your own reducers

**Today:** writing your own reducers, and a first look at `add_messages`, the reducer behind every chat agent.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week02_state_in_depth/day2_custom_reducers
```

Yesterday's reducer, `operator.add`, covers "add to a list" and "add to a number". But sometimes you want something else: keep only the best score, merge some settings, or skip duplicates. For those, you write the reducer yourself. It's just a function.

---

## Learn: a reducer is a function you can write

Every reducer has the same shape:

```python
def my_reducer(current, update):
    return ...   # the new value
```

LangGraph calls it with **the key's current value** and **the update a node returned**, and stores whatever it returns. Yesterday's `operator.add(current, update)` was exactly this shape.

**Open `demos/custom_reducers.py` in your editor.** It has two reducers at the top:

```python
def keep_highest(current: int, update: int) -> int:
    return max(current, update)


def merge_dicts(current: dict, update: dict) -> dict:
    return {**current, **update}
```

and attaches them to a state, just like yesterday:

```python
class GameState(TypedDict, total=False):
    best_score: Annotated[int, keep_highest]
    settings: Annotated[dict[str, str], merge_dicts]
```

`{**current, **update}` makes a new dict with everything from `current`, then everything from `update` on top. Where both have the same key, `update` wins.

Run it:

```bash
uv run demos/custom_reducers.py
```

```
Section 1: {'best_score': 75, 'settings': {}}
Section 2: {'best_score': 0, 'settings': {'volume': 'loud', 'music': 'off', 'difficulty': 'hard'}}
```

**Section 1** runs three rounds that score 40, 75 and 60. Each node just reports its own score, and `keep_highest` keeps the best one. None of the nodes need to know what the others scored.

**Section 2** starts with `{'volume': 'loud'}`. One node turns the music off and the next picks hard mode. Each returns only the setting it changed, and `merge_dicts` keeps all of them.

Notice that both sections also show the other key, with its empty starting value: `{}` and `0`. As yesterday, a key with a reducer always starts empty.

### Three rules for writing a reducer

1. **Take `(current, update)` and return the new value.** In that order.
2. **Return a new value, and don't change `current` or `update`.** Make a copy first if you need to change something, like `list(current)` or `dict(current)`. The tests check this. A reducer that changes the old value in place can change data that other code is still holding on to, and that kind of bug is very hard to track down.
3. **Make it work from empty.** The first time a reducer runs, `current` is the empty starting value (`[]`, `{}`, `0`). Make sure your reducer still gives the right answer then.

## Do: exercise 1, places visited

**Open `exercises/ex1_places_visited.py`.** Three nodes report the places the hero walked through, and some places come up more than once. Write `add_unique()`, the reducer at the top of the file, by following its docstring. The state already uses it.

```bash
uv run pytest -k ex1
```

When it passes, run the file to see the whole graph:

```bash
uv run exercises/ex1_places_visited.py
```

---

## Learn: a reducer can do more than combine

A reducer decides what an update **means**, so it can give certain updates a special meaning. A common one is "a value of `None` means remove this key". With `merge_dicts` from the demo, a node can add or change a setting, but it has no way to remove one. Returning `{'music': None}` would just set the music to `None`.

If the reducer treats `None` as "remove", then a node can write `{'music': None}` to turn a setting off completely. You'll see this kind of pattern again in the capstone, and in `add_messages` below.

## Do: exercise 2, game settings

**Open `exercises/ex2_settings.py`** and write `merge_settings()` by following its docstring. Remember rule 2: start from a copy.

```bash
uv run pytest -k ex2
```

---

## Learn: a preview of messages

From week 4 on, your graphs will talk to an LLM. A conversation with an LLM is a list of **messages**, each with a role: the user said this, the AI replied that. That list is state, and it has a reducer, `add_messages`, which comes with LangGraph.

You don't need to know much about messages yet. Week 4 covers them properly. Today is a quick look, so that they're familiar when you meet them.

**Open `demos/messages_preview.py` in your editor.** It has a "bot" node that pretends to be an LLM. Read it, then run it:

```bash
uv run demos/messages_preview.py
```

```
HumanMessage: 'Ada'
AIMessage: 'Hello, Ada!'
Messages now: 4
Last reply: Hello, Ada again!
After the edit: 4 messages, and the first is '(edited)'
```

The numbered comments in the file match these points:

1. `MessagesState` is a ready-made state class with one key, `messages`, whose reducer is `add_messages`. You use it like any other state class. The node returns **only its new message**, and `add_messages` adds it to the list, just like `operator.add` did yesterday.
2. You can pass plain `('user', 'Ada')` pairs. `add_messages` turns them into proper message objects: `HumanMessage` for the user, and `AIMessage` for the AI. Each message also gets an `id`.
3. To carry on a conversation, pass the old messages back in with a new one added. Week 6 shows how a graph can remember the conversation for you.
4. This is where `add_messages` does more than `operator.add`. A message whose `id` matches one already in the list **replaces** it instead of being added. That's how you edit a message. The demo also calls `add_messages` directly, because a reducer is an ordinary function.

## Do: exercise 3, an echo bot

**Open `exercises/ex3_echo_bot.py`.** Write the `echo()` node by following its docstring. It's your first chat graph, and it doesn't need an LLM yet.

```bash
uv run pytest -k ex3
```

Then run the file to see the conversation:

```bash
uv run exercises/ex3_echo_bot.py
```

---

## Quiz: check what stuck

Six quick questions on writing reducers. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A reducer is any function that takes `(current, update)` and returns the new value.
2. Return a new value, and never change `current` or `update` in place.
3. The first call gets the empty starting value as `current`, so make sure the reducer works from empty.
4. A reducer can give an update a special meaning, like "None means remove".
5. `MessagesState` has one key, `messages`, with the `add_messages` reducer. It adds new messages, and replaces a message that has the same `id`.

**Tomorrow:** other ways to write the state class, using dataclasses and Pydantic, and when each one is worth it.
