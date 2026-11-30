# Day 5 capstone: the game asks you

**Today:** Lanternfell's game master stops to ask you before anything risky, and when the story needs a real choice.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week07_human_in_the_loop/day5_capstone
```

Until now, the game master did whatever it thought you meant. Walk into the trapped crypt by mistake, and you'd lost 6 HP before you knew it was there. When you're done today, it plays like this:

```
You are at the Old Ruins. Ways out: west, north.
HP 16 | Gold 36 | dagger x1, rope x1, rusty key x1
> let's see what's north
  > go north
There is a trap in the Crypt. You will lose 6 HP. Go in anyway? (yes / no)

? yes
    You go north to the Crypt.
    A trap! You lose 6 HP.
You stride into the crypt, and a blade swings from the wall. You make it through, bleeding.
```

And because the question is saved like everything else, you can quit while it's waiting, and it's still there when you come back.

## The big idea: the question is part of the save

Nothing about the game's graph changes shape. It's still week 6's turn graph, with week 5's game master inside it:

```mermaid
graph TD
    START([START]) --> play_turn
    play_turn --> END([END])
```

The new part is two of the game master's tools. They can call `interrupt()`, as on day 4. When one does, the pause goes all the way up:

1. The tool stops inside the game master's tools node.
2. The game master's loop is running inside `play_turn`, so `play_turn` stops too.
3. The turn graph saves the pause in the slot, and `invoke()` returns with the question in `'__interrupt__'`.

When the answer comes back with `Command(resume=...)`, it goes back down the same way. `play_turn` runs again from its first line (day 1), and calls the game master again. The game master's loop has its own save from before the question, so it carries on from there, and the tool runs again with the answer. The model isn't asked again, so nothing is said or paid for twice.

| | Week 6 | Now |
|---|---|---|
| A turn | runs from start to end | can stop on a question |
| `play()` returns | the reply | the reply, or the question |
| Answering | (none) | `answer()` resumes the turn |
| After you quit | the game is saved | the game, and any question waiting, are saved |

## Where the code goes

Your code goes in a new file, **`lanternfell/choices.py`**, at the top of the repo. It's already there. Most of it is done for you: the game master with its new tools, and week 6's turn graph built around it. You write the parts marked Step 1 to Step 4. Each one's instructions are in its docstring, or in comments where the docstring is for the model.

It **reuses** week 6's `saves.py` (for `new_game()`, `load_game()` and `undo()`) and week 5's `game_master.py`, so both capstones need to pass their tests.

## Step 1: ask

Write `ask()`, which every question in the game goes through. It pauses with the question and its choices, and keeps asking until the answer is one of the choices: day 3's loop, with its limit. After three answers that match nothing, it returns `None`. The tools treat that as "no clear answer": `go` stays put, and `ask_player` tells the game master not to choose for the player.

```bash
uv run pytest -k step1
```

## Step 2: the tools that ask

Two tools use `ask()`:

- **`ask_player`** is new. The game master calls it when the story needs a real decision, with a question and two to four choices. It tells the game master what the player chose.
- **`go`** replaces week 5's. Before playing the move, it asks about each trapped room on the route, using the `trapped_rooms()` helper. A no means the hero stays put.

Both start by checking `may_ask()`, which is done for you. The model can ask for several tools in one reply, and they all run at once. Only the first one that acts or asks may go ahead, so the game never waits on two questions at the same time.

```bash
uv run pytest -k step2
```

## Step 3: play and answer

`play()` is week 6's `play()`, with one change: if the turn stopped on a question, return the question instead of the reply. `answer()` carries the paused turn on, with `Command(resume=...)`, and returns the same kind of thing: the reply, or another question if there is one.

```bash
uv run pytest -k step3
```

## Step 4: a question that waits

`waiting_question()` reads the question a slot is waiting on, or `None`, with `get_state()`, as on day 1. The game uses it when it starts, so a question left waiting when you quit is asked again.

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

Choose last week's slot, or a new one. Walk to the Old Ruins and try to go north. Answer `no`, then try again and answer `yes`. Quit while a question is waiting, start the game again, and it asks you again. Try saying something like "I'm not sure where to go, help me decide", and see if the game master gives you a choice. How often it asks depends a lot on your model.

The questions only come from the game master. Without a model, the game plays plain commands, as before, and never asks.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **Drink with care.** Make the `use` tool ask before drinking a potion when the hero's HP is already full.
2. **A spending limit.** Make the `buy` tool ask before spending more than half the hero's gold.
3. **Undo a question.** Typing `undo` while a question is waiting is treated as an answer. Make it cancel the question instead. Hint: `update_state()` from week 6 can fork from the save before the turn.

## This week you learned

1. `interrupt(value)` pauses a graph inside a node or tool, and needs a checkpointer. The question is in `result['__interrupt__']`.
2. `Command(resume=answer)` carries on. The node runs again from the top, and `interrupt()` returns the answer.
3. A review node lets a person approve, edit or reject before anything happens.
4. Ask again in a loop until the answer makes sense, with a limit on the tries. Keep side effects away from code that runs again.
5. Breakpoints (`interrupt_before`, `interrupt_after`) pause a graph for debugging, and `invoke(None, config)` carries on.

**Next week:** long-term memory. Characters remember you, even in a new save.
