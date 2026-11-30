# Day 5 capstone: characters who remember you

**Today:** Lanternfell's innkeeper remembers your hero across every save, the game master takes notes about you, and a long adventure is summarised so it never loses the plot.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week08_long_term_memory/day5_capstone
```

Until now, every save slot was a world of its own. Die in the Crypt as Ada, start a new game as Ada, and nobody in Lanternfell had ever heard of you. When you're done today, it plays like this:

```
Which save slot? Type a new name to start a new game: second-try
What is your name, traveller? Ada
...
At the Lantern Inn, by the North Gate:
Ada! I heard the Crypt nearly had you last time. Mind the traps, and take a torch.

Ada the Clever sets out from Lanternfell.
```

And within one long adventure, the game master keeps a short story so far, so it remembers the woodcutter you met twenty turns ago, without being sent every word since.

## The big idea: two kinds of memory, side by side

This week you met both kinds. Today the game uses them together:

| | The checkpointer (week 6) | The store (this week) |
|---|---|---|
| Holds | each save slot: the explorer, the story so far, any question waiting | each hero's memories, by name |
| Shared by | one slot only | every slot |
| Saved to | `lanternfell_saves.sqlite` | `lanternfell_memories.sqlite` |
| `undo` | takes back a turn | doesn't touch it: memories stay |

The turn graph doesn't change shape. It's still week 6's, with week 7's game master inside, now compiled with a store as well:

```mermaid
graph TD
    START([START]) --> play_turn
    play_turn --> END([END])
```

The store reaches every part of the game:

1. **The innkeeper** reads the hero's memories when a new game starts, before any turn is played. That's `greet()`, which uses the store directly, like day 1's guestbook.
2. **`play_turn`** gets the store as `runtime.store`, as on day 1. When an adventure ends, it remembers how.
3. **The game master** is a graph inside `play_turn`. It's compiled with the same store, so its node puts your memories in its prompt, and its `remember_this` tool saves new ones, as on day 3.

The story so far lives in the **checkpointer**, not the store, because it belongs to one adventure. It's day 4's summary: the latest turns word for word, and a summary of the rest.

## Where the code goes

Your code goes in a new file, **`lanternfell/memory.py`**, at the top of the repo. It's already there. Most of it is done for you: the game master with its memories, the turn graph with a store, and the file the memories are saved in. You write the parts marked Step 1 to Step 4. Each one's instructions are in its docstring, or in comments where the docstring is for the model.

It **reuses** week 7's `choices.py` (for its tools, and for `play()`, `answer()` and `waiting_question()`), week 6's `saves.py` and week 5's `game_master.py`, so those capstones need to pass their tests.

## Step 1: remember and recall

Write `hero_namespace()`, `remember()` and `recall()`. Every memory in the game goes through these, and they keep each hero's memories apart: Ada's never leak into Bram's.

There's one new idea in `remember()`: the **key is the text itself**. In week 7 you saw a tool run again after a question. If a note was saved with a random key, running again would save it twice. With the text as the key, the second save just replaces the first.

```bash
uv run pytest -k step1
```

## Step 2: the innkeeper

Write `remember_ending()`, which remembers how an adventure ended, and `greet()`, the innkeeper's welcome. With a model, the innkeeper says it in her own words. Without one, she uses a plain line, so the game still remembers you with no `.env`.

`play_turn` (done for you) calls `remember_ending()` on the turn the adventure ends.

```bash
uv run pytest -k step2
```

## Step 3: the game master remembers

Write the `remember_this` tool, which the game master calls when you tell it something worth remembering, and `memory_prompt()`, which puts your memories and the story so far into its system prompt. Use day 3's guards: `check_note()` before saving, and `notes_block()` in the prompt.

```bash
uv run pytest -k step3
```

## Step 4: the story so far

Write `update_story()`. After every turn, `play_turn` adds the turn to the story. When the story gets longer than `MAX_STORY` turns, `update_story()` summarises all but the newest few, as on day 4, folding in the old summary.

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

Start a new slot, and the innkeeper greets a new face. Tell the game master something about your hero, like "Ada is terrified of spiders, remember that". Play until the adventure ends: escape, or walk into the Crypt with low HP. Then start **another** new slot with the same name, and listen to the innkeeper. Try a different name too: nobody remembers them.

The memories are in `lanternfell_memories.sqlite` at the top of the repo. Delete it to make Lanternfell forget everyone. Your save slots are in their own file, so they don't change.

How well the game master uses its memories, and how often it saves new ones, depends a lot on your model. Week 4, day 1 recommends models that are better with tools.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **Forget me.** Add a `forget` command to the game that deletes every memory of the current hero. Search the hero's namespace, and delete each item.
2. **Search by meaning.** Make the store search by meaning, as on day 2, with `SqliteStore(connection, index=memory_index())`. Then give the game master a `recall` tool that searches the memories with a query, instead of putting all of them in the prompt.
3. **A hall of heroes.** `list_namespaces(prefix=('heroes',))` lists every hero the store knows. Print them when the game starts, with how each one's last adventure ended.

## This week you learned

1. A checkpointer remembers one thread. A store remembers across every thread, under namespaces and keys you choose.
2. `compile(store=...)` and `create_agent(store=...)` give nodes and tools `runtime.store`. The store only holds what your code puts there.
3. A store with an `index` finds memories by meaning, with a score for each. Keep only the good matches.
4. A model can choose what to remember: in a memory node every turn, or with memory tools when it decides.
5. Trim what a long conversation sends the model, or summarise the old part and remove it with `RemoveMessage`.

**Next week:** streaming and async. The narration types itself out live, word by word.
