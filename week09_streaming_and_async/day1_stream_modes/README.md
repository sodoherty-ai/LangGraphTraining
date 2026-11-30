# Day 1: Stream modes

**Today:** what streaming is for, a node that sends its own news while it works, and several stream modes at once.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week09_streaming_and_async/day1_stream_modes
```

In week 1 you met `stream()` as a debugger: it hands you something after every step, so you can see who changed what. This week it's for **players**. A game master that thinks for ten seconds and then dumps a wall of text feels broken. One that says "Rolling the dice..." and then types its story out word by word feels alive. By the end of the week, Lanternfell does that, in a web page.

Today needs no model, so `.env` doesn't matter and everything runs instantly.

## A quick word on `yield`

`stream()` returns a **generator**: something you loop over that makes each item only when the loop asks for the next one. You can write your own with `yield`:

```python
def count_to(limit):
    for number in range(1, limit + 1):
        yield number  # hand this one over, and wait to be asked for the next


for number in count_to(3):
    print(number)
```

A function with `yield` in it doesn't run when you call it. It runs a little at a time, as the loop asks. That's exactly what streaming needs: each item goes out the moment it's ready. You'll write generators all week. `yield from other_generator` hands over everything another generator makes.

---

## Learn: sending news from inside a node

**Open `demos/the_bakery.py` in your editor.** The baker's morning is a three-step graph: bake, load the cart, deliver. The demo streams it four ways. Run it:

```bash
uv run demos/the_bakery.py
```

```
stream_mode='values':
  {'loaves': 0, 'on_cart': 0, 'log': []}
  {'loaves': 12, 'on_cart': 0, 'log': ['Twelve loaves out of the oven.']}
  {'loaves': 12, 'on_cart': 12, 'log': ['Twelve loaves out of the oven.', 'The cart is loaded.']}
  {'loaves': 12, 'on_cart': 0, 'log': ['Twelve loaves out of the oven.', 'The cart is loaded.', '12 loaves delivered to the inn.']}

stream_mode='updates':
  {'bake': {'loaves': 12, 'log': ['Twelve loaves out of the oven.']}}
  {'load_cart': {'on_cart': 12, 'log': ['The cart is loaded.']}}
  {'deliver': {'on_cart': 0, 'log': ['12 loaves delivered to the inn.']}}

stream_mode='custom':
  The oven is hot.
  The bread is rising.
  The cart rattles down the hill.

stream_mode=['updates', 'custom'], version='v2':
  custom The oven is hot.
  custom The bread is rising.
  updates {'bake': {'loaves': 12, 'log': ['Twelve loaves out of the oven.']}}
  updates {'load_cart': {'on_cart': 12, 'log': ['The cart is loaded.']}}
  custom The cart rattles down the hill.
  updates {'deliver': {'on_cart': 0, 'log': ['12 loaves delivered to the inn.']}}
```

The numbered comments match these points:

1. **`stream_mode='values'`**, from week 1: the whole state after every step, starting with the input.
2. **`stream_mode='updates'`**, from week 1: only what each node returned, under the node's name.
3. **`runtime.stream_writer`** sends anything you like **from inside a node**, and **`stream_mode='custom'`** hands it to you. It goes out the moment it's written, while the node is still working. `values` and `updates` can't do that: they only arrive once a step has finished.

`runtime` is the same one as in week 4, the one that also holds `runtime.context` and `runtime.store`. Here the graph has no context, so the node takes plain `runtime: Runtime`.

The writer only sends to a stream that asked for `'custom'`. And `invoke()` is a stream underneath: it runs the graph with `stream_mode='values'`, and hands you only the last state. `'custom'` isn't in its modes, so under `invoke()`, or any stream without `'custom'`, `stream_writer` quietly does nothing. That means a node can always call it, and `invoke()` still works.

That's how a slow step tells the player what it's doing: "The game master is rolling dice...".

## Do: exercise 1, the town crier

**Open `exercises/ex1_the_town_crier.py`.** Lanternfell is getting ready for the lantern festival, and each job takes a while. Write the `hang_lanterns` node, which calls out after every batch of ten lanterns, and `cry_news()`, a generator that yields each piece of news the moment it's sent.

```bash
uv run pytest -k ex1
```

The last test checks that your news really streams: the graph it uses breaks on its second step, so the first piece of news has to come out before that step runs.

Then listen to the crier, and watch the news arrive half a second apart, not all at once:

```bash
uv run exercises/ex1_the_town_crier.py
```

## Learn: more than one mode at once

Look at part 4 of `demos/the_bakery.py`. A player wants the news *and* the results. You can pass a **list** of modes, and get every kind of part from one run.

4. **`stream_mode=['updates', 'custom']`** with **`version='v2'`** makes every part a dict that says where it came from: `part['type']` is the mode, and `part['data']` is what that mode sent. Notice the order: the oven's news comes out *before* `bake`'s update, because it was sent while `bake` was still working.

With `version='v2'`, parts have this shape even with only one mode, so the code that reads them never has to change. Older examples, without `version='v2'`, get a tuple `(mode, data)` for each part instead. Both work. This course uses `version='v2'` whenever it streams more than one mode, because a dict with names is easier to read than a tuple.

These are the stream modes. You've now used three. The fourth is tomorrow:

| Mode | Each part is | You'll use it for |
|---|---|---|
| `'values'` | the whole state, after every step | showing the full picture, as week 5's `run_and_show()` does |
| `'updates'` | what one node returned, under its name | following who did what, and spotting a question (day 4) |
| `'custom'` | anything a node sends with `stream_writer` | progress, like "Rolling dice..." |
| `'messages'` | one piece of a model's reply, as it's written | text that types itself out (day 2) |
| `'debug'`, `'tasks'`, `'checkpoints'` | details of each step and save | digging into a problem, rarely needed |

## Do: exercise 2, the mill ledger

**Open `exercises/ex2_the_mill_ledger.py`.** The miller wants two things from the harvest: everything the workers called out, and the sacks at the end. Write `follow()`, which gets both from **one** run, with two modes.

```bash
uv run pytest -k ex2
```

Then read the ledger:

```bash
uv run exercises/ex2_the_mill_ledger.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. Streaming is for people waiting on a graph: they see each step, or news from inside a step, as it happens.
2. A generator, with `yield`, hands over each item the moment it's made: just what streaming needs.
3. `runtime.stream_writer(...)` sends anything from inside a node, at once, and `stream_mode='custom'` receives it. Without `'custom'`, as under `invoke()`, it does nothing.
4. Pass a list of modes to get several kinds of part from one run. With `version='v2'`, each part is a dict with `'type'` and `'data'`.

**Tomorrow:** the mode that makes a game feel alive: a model's reply, word by word, as it's written.
