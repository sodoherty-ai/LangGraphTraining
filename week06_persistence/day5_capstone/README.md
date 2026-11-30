# Day 5 capstone: save, load and undo

**Today:** Lanternfell gets save slots that survive a restart, and an undo command built on the checkpoint history.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week06_persistence/day5_capstone
```

Until now, quitting Lanternfell lost the game. When you're done today, you can play like this:

```
Saved games: tam
Which save slot? Type a new name to start a new game: tam

Welcome back. Tam the Quick sets out from Lanternfell.
...
You are at the Old Ruins. Ways out: west, north.
HP 15 | Gold 42 | dagger x1, rope x1, rusty key x1
> undo
Time folds back on itself. You are where you were a turn ago.

You are at the Whispering Wood. Ways out: south, east, north.
HP 15 | Gold 42 | dagger x1, rope x1
```

## The big idea: a turn is a save

The game gets a new graph, with one node, `play_turn`, that plays one turn. It's compiled with a checkpointer, so the game is saved after every turn:

```mermaid
graph TD
    START([START]) --> play_turn
    play_turn --> END([END])
```

`play_turn` doesn't know anything new. It calls week 5's game master, or week 3's `explore.py` if there's no model, exactly as `__main__.py` used to. The difference is where the explorer lives:

| | Before | Now |
|---|---|---|
| Between turns | `__main__.py` keeps it in a variable | the checkpointer keeps it in a save |
| Each turn's input | the whole explorer, plus what you typed | only what you typed |
| After you quit | gone | still in `lanternfell_saves.sqlite` |
| A save slot | (none) | a thread, named by the player |
| Undo | (none) | fork from an older save in the history |

The state has three keys: the `explorer`, the `action` the player typed, and the `reply` the game gave. The model goes in the `Context`, as always, because it's never saved.

## Where the code goes

Your code goes in a new file, **`lanternfell/saves.py`**, at the top of the repo. It's already there, with the state, the context and a `slot_config()` helper. You write the rest, one step at a time. Each function's instructions are in its docstring.

It **reuses** week 5's `game_master.py` and week 3's `explore.py`, so the week 5 capstone needs to pass its tests.

## Step 1: the turn graph

Write `play_turn()`, which plays one turn with the game master or with plain commands, then `build_graph()`, which compiles the graph with the checkpointer it's given.

```bash
uv run pytest -k step1
```

## Step 2: new game, load and play

Three short functions:

- `new_game()` saves a brand new game with `update_state()`, without playing a turn. `as_node='play_turn'` makes the save look like a finished turn, as on day 4.
- `load_game()` reads the explorer back with `get_state()`, or returns `None` for an empty slot, as on day 1.
- `play()` runs one turn. Its input is only `{'action': action}`. The checkpointer brings back the rest.

```bash
uv run pytest -k step2
```

## Step 3: undo

Undo goes back to the save from before the last turn, using day 3's history and day 4's fork. One player turn makes several saves (one when the input arrives, one before `play_turn` and one after it), and the game master can move the turn number on by more than one, so the docstring tells you how to find the right one: the newest finished save from an earlier turn number.

Then it forks from that save with a new reply. The fork becomes the newest save, so the next `play()` carries on from there. The turn you undid is still in the history, but the game never goes back to it.

```bash
uv run pytest -k step3
```

## Step 4: save slots on disk

`open_saves()` returns a `SqliteSaver` for a file, as on day 2, and `save_slots()` lists every slot in it.

```bash
uv run pytest -k step4
```

When every test passes:

```bash
uv run pytest
```

## Play it

The game's `__main__.py` needs this week's version. Copy it over yours, from this day's folder:

```bash
cp solutions/lanternfell/__main__.py ../../lanternfell/__main__.py
```

Then from the top of the repo:

```bash
uv run -m lanternfell
```

Play a few turns, quit, and start it again. Choose the same slot, and you're where you left off. Try `undo` after a bad move, or after you die. Start a second slot with a different name, and check the two games don't mix.

Your saves are in `lanternfell_saves.sqlite`, at the top of the repo. Git ignores it. Delete it to wipe every save.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **What if?** Add a `what_if(graph, slot, turns_back, action)` that forks from a few turns ago, plays a different action there, and prints where the hero ends up. Then undo back to the main story. Every branch stays in the history.
2. **Delete a slot.** Add a `delete` command that forgets the current slot with `checkpointer.delete_thread()`, as on day 2.
3. **Turn history.** Add a `history` command that prints the reply from every finished save, oldest first, as a chronicle of the adventure.

## This week you learned

1. A checkpointer saves the state after every step. `InMemorySaver` lasts until the program ends, and `SqliteSaver` saves to a file.
2. A thread is one saved state, chosen by its `thread_id`. Every `invoke()` needs one once there's a checkpointer.
3. `get_state()` reads the newest save, and `get_state_history()` gives every save, newest first.
4. `invoke(None, snapshot.config)` replays from an old save. `update_state()` changes a save, or forks from an old one.
5. The state is what gets saved, so it must be plain data. The model stays in the context.

**Next week:** human in the loop. The game master stops and asks you before anything risky.
