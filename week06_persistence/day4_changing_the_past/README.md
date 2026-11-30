# Day 4: Changing the past

**Today:** editing a save with `update_state()`, and forking the story from an old save to see what else could have happened.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week06_persistence/day4_changing_the_past
```

Yesterday you replayed from an old save, with the state exactly as it was. Today you'll **change** a save first. Change the newest one, and you've edited the state. Change an old one, and you've made a fork: a new branch of the story, starting from that moment.

---

## Learn: update_state

**Open `demos/what_if.py` in your editor.** Run it:

```bash
uv run demos/what_if.py
```

```
Story:    A troll blocks the left path. You pay it 10 gold. | gold 5
Cheat:    gold 105
What if:  The right path leads to a chest with 20 gold in it. | gold 35
Newest:   The right path leads to a chest with 20 gold in it.
Endings in the history: ['A troll blocks the left path. You pay it 10 gold.', 'The right path leads to a chest with 20 gold in it.']
```

The numbered comments match these points:

1. **`update_state(config, changes)`** makes a new save with the changes in it. It runs no nodes. The changes go through the **reducers**, as if a node had returned them. `gold` adds, so sending `100` added 100, it didn't set the gold to 100.
2. **Pass an old save's config to fork from there.** `update_state()` gives back the config of the new save it made. That save is the start of the fork.
3. **`invoke(None, fork)`** runs on from the fork, as you did yesterday. The old save is from before the cheat, so the cheat isn't in this branch.
4. **The fork is now the newest save**, so `get_state(config)` shows the new ending. The first story is still in the history. Nothing is ever overwritten.

## Learn: as_node

When `update_state()` makes a save, it acts as if a node had just returned the changes, and LangGraph needs to know which node, to work out what runs next. Usually it can tell by itself: it's the node that ran last. You can also say, with `as_node`:

```python
graph.update_state(config, {'hp': 20, 'place': 'the camp'}, as_node='make_camp')
```

That save looks as though `make_camp` had just finished, so its `.next` is whatever comes after `make_camp`. `invoke(None, config)` then runs from there. This is how you set up a brand new thread at any point in the graph, without running the steps before. You'll use it in the capstone, to start a new game.

## Do: exercise 1, the healer

**Open `exercises/ex1_the_healer.py`.** Write `give_potion()`, which adds HP to the newest save, and `start_at_camp()`, which sets up a new hero who's ready to march.

```bash
uv run pytest -k ex1
```

Then visit the healer:

```bash
uv run exercises/ex1_the_healer.py
```

## Do: exercise 2, what if?

**Open `exercises/ex2_what_if.py`.** The hero guessed the troll's riddle wrong. Write `what_if()`: find the save from before a node, fork it with some changes, and run the new branch.

```bash
uv run pytest -k ex2
```

Then try the riddle again:

```bash
uv run exercises/ex2_what_if.py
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

1. `update_state(config, changes)` makes a new save with the changes, without running any nodes.
2. The changes go through the reducers, as if a node had returned them.
3. Pass an old save's config to fork. The fork becomes the newest save, and the old branch stays in the history.
4. `invoke(None, fork_config)` runs the new branch.
5. `as_node` says which node the update counts as, which decides what runs next.

**Tomorrow:** the capstone. Lanternfell gets save slots, and an undo command.
