# Week 6: Persistence and time travel

Every graph so far has forgotten everything as soon as `invoke()` returned. This week a graph **remembers**. A checkpointer saves the state after every step, in memory or in a file, so a game can stop and carry on later. And because it keeps every save, not just the last, you can go back in time: read the history, run again from an old save, or change the past and see what else could have happened.

By the end of the week, Lanternfell has save slots that survive a restart, and an undo command.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Checkpointers and threads](day1_checkpointers_and_threads/README.md) | Build a quest board that remembers each adventurer, then read an innkeeper's memory | 40 min |
| 2 | [Saving to disk](day2_saving_to_disk/README.md) | Keep a moneylender's ledger in a file, then list and forget guests | 40 min |
| 3 | [History and replay](day3_history_and_replay/README.md) | Read a march back from its saves, then retry a lock without sneaking in twice | 45 min |
| 4 | [Changing the past](day4_changing_the_past/README.md) | Heal a hero's save, then fork a riddle to see the other ending | 45 min |
| 5 | [Capstone: save, load and undo](day5_capstone/README.md) | Lanternfell saves every turn, in slots, with undo | 1 hour |

## By the end of the week you'll be able to

- give a graph a checkpointer, and keep a separate state for each user with threads
- save to a SQLite file, so the state survives a restart
- read a thread's newest state, and its whole history
- replay a graph from any old save
- change a save with `update_state()`, and fork the story from the past

## Before you start

You should have finished [week 5](../week05_tools_and_agents/README.md). This week's capstone builds on the week 5 game master, so its tests should pass.

Days 1 to 4 don't use a model at all, so they run instantly and `.env` doesn't matter. The capstone uses your model when you play, as in week 5.

This week adds a new package (`langgraph-checkpoint-sqlite`, for saving to a file). From the top of the repo, install it:

```bash
uv sync
```

Then check everything works:

```bash
uv run pytest week06_persistence --solutions
```

The last line of the output should say `45 passed`. Then start with [day 1](day1_checkpointers_and_threads/README.md).
