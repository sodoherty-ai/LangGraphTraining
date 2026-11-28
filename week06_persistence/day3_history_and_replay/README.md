# Day 3: History and replay

**Today:** reading every save a thread has made, and running the graph again from an old one.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week06_persistence/day3_history_and_replay
```

A checkpointer doesn't only keep the newest save. It saves after **every step**, and it keeps them all. That's a complete history of the run, and you can go back to any point in it. LangGraph calls this **time travel**.

---

## Learn: the history of a thread

**Open `demos/potion_history.py` in your editor.** Run it:

```bash
uv run demos/potion_history.py
```

```
Brewing:
  (adding herbs)
  (heating)
  (bottling)
Colour: green

History:
  step  3  next ()               {'steps': ['herbs', 'heat', 'bottle'], 'colour': 'green'}
  step  2  next ('bottle',)      {'steps': ['herbs', 'heat']}
  step  1  next ('heat',)        {'steps': ['herbs']}
  step  0  next ('add_herbs',)   {'steps': []}
  step -1  next ('__start__',)   {}

Bottling again:
  (bottling)
Colour: gold
```

Your colours will differ. The numbered comments match these points:

1. **`get_state_history(config)`** gives every save on the thread, **newest first**. Each one is a **snapshot**, the same kind of object `get_state()` gives you.
2. **Each snapshot holds**:
   - `.values`, the state at that moment
   - `.next`, a tuple of the nodes that run next. An empty tuple, `()`, means the run had finished.
   - `.metadata['step']`, the step number. Step `-1` is the save from before the input arrived, and step `0` is the input itself.
   - `.config`, which holds that save's own `checkpoint_id`. It's how you point back at it.
3. **To go back to a save, find it in the history.** Here, it's the one whose next node is `'bottle'`.
4. **`invoke(None, snapshot.config)`** runs the graph on from that save. `None` means "no new input, carry on from what's saved". Only `bottle` ran again. The herbs and the heat were already in the save, so they didn't happen twice.

Read the history from the bottom up, and it's the run in order. Each save is one step further on.

## Do: exercise 1, the chronicle

**Open `exercises/ex1_the_chronicle.py`.** The march is done. Write `chronicle()`, which returns the place in every save, oldest first, and `place_at_step()`, which finds one save by its step number.

```bash
uv run pytest -k ex1
```

Then read the chronicle:

```bash
uv run exercises/ex1_the_chronicle.py
```

## Learn: replaying from a save

Running on from an old save is called **replaying**. It's useful whenever something partway through a run should be tried again, but the steps before it shouldn't:

- a dice roll, or a model's reply, that you'd like to try again
- a node that failed because a server was down, once it's back
- a long run, where only the last step needs to change

The replay doesn't wipe the old run. It adds new saves after the one you went back to, and those become the thread's newest. So `get_state()` shows the new ending, and `get_state_history()` still holds both. Tomorrow you'll use that to explore "what if?".

## Do: exercise 2, try the lock again

**Open `exercises/ex2_try_again.py`.** Write `save_before()`, which finds the save from just before a node, then `try_again()`, which replays from it. Each node adds its name to `NODES_RUN`, so you can see that the thief doesn't sneak in twice.

```bash
uv run pytest -k ex2
```

The tests swap in a lock that fails the first time and opens the second, so they always get the same result.

Then send in the thief:

```bash
uv run exercises/ex2_try_again.py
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

1. A checkpointer saves after every step, and keeps every save.
2. `get_state_history(config)` gives the snapshots, newest first.
3. A snapshot has `.values`, `.next`, `.metadata['step']` and `.config`. Empty `.next` means the run had finished.
4. `invoke(None, snapshot.config)` replays from that save. The steps before it don't run again.
5. A replay adds new saves, which become the newest. The old ones are still in the history.

**Tomorrow:** changing a save, and forking the story.
