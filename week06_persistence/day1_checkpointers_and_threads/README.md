# Day 1: Checkpointers and threads

**Today:** making a graph remember, from one `invoke()` to the next, with a separate memory for each player.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week06_persistence/day1_checkpointers_and_threads
```

Every graph you've built so far forgets everything when `invoke()` returns. The Lanternfell game gets around that by handing the whole explorer back in on every turn. That works, but the game has to keep it safe, and if you quit, it's gone.

A **checkpointer** fixes that. It saves the graph's state after every step. The next `invoke()` loads the saved state and carries on from there. This week needs no model, so `.env` doesn't matter, and everything runs instantly.

---

## Learn: a checkpointer remembers

**Open `demos/tavern_tab.py` in your editor.** Run it:

```bash
uv run demos/tavern_tab.py
```

```
No checkpointer: ['pie']
Tam's tab:      ['ale', 'pie']
Mara's tab:     ['stew']
A new thread:   {}
No thread_id:   Checkpointer requires one or more of the following 'configurable' keys: thread_id, checkpoint_ns, checkpoint_id
```

The numbered comments match these points:

1. **Without a checkpointer, each `invoke()` starts from nothing.** The ale is forgotten by the time the pie arrives.
2. **`compile(checkpointer=InMemorySaver())`** turns saving on. `InMemorySaver` keeps the saves in your computer's memory, so they last until the program ends. Tomorrow you'll save to a file instead.
3. **A thread is one saved conversation.** You pick its id, and pass it in the config: `{'configurable': {'thread_id': 'tam'}}`. Tam's orders and Mara's orders are in different threads, so they never mix.
4. **`get_state(config)`** reads a thread's saved state without running anything. Its `.values` is the state. A thread that has never run has empty values, `{}`.
5. **Once there's a checkpointer, every `invoke()` needs a `thread_id`.** Leave it out and LangGraph stops with that error, rather than guessing which save you meant.

Look at what the second `invoke()` on Tam's thread did. The input `{'order': 'pie'}` went on top of the saved state, through the reducers, exactly like week 2's rules. `order` has no reducer, so the pie replaced the ale. `tab` adds lists, so the pie joined the ale. A checkpointer doesn't change the rules. It only means the state you start from isn't empty.

## Do: exercise 1, the quest board

**Open `exercises/ex1_the_quest_board.py`.** The node is done. Write `build_graph()`, which takes the checkpointer as an argument (so the tests can pass their own), and `take_quest()`, which runs the graph on the adventurer's own thread.

```bash
uv run pytest -k ex1
```

Then pin some quests:

```bash
uv run exercises/ex1_the_quest_board.py
```

## Learn: a thread is a save slot

Think of a thread as a save slot in a game. Each one holds a whole state, and you choose which one to load by its id. Some things that make good thread ids:

- a player's name, so each player has their own game
- a chat id, so each conversation remembers only itself
- a name the player chooses, like `'tam-hard-mode'`, so one player can keep several games

The checkpointer doesn't care what the id means. It only uses it to find the right save.

## Do: exercise 2, the innkeeper's memory

**Open `exercises/ex2_the_innkeepers_memory.py`.** The inn's graph is done. Write `guest_config()`, then `nights_stayed()`, which reads the saved state with `get_state()`. Don't `invoke()` the graph to find out, or you'd book another stay.

```bash
uv run pytest -k ex2
```

Then check on the guests:

```bash
uv run exercises/ex2_the_innkeepers_memory.py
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

1. A checkpointer saves the state after every step, so the next `invoke()` carries on from there.
2. Pass it with `compile(checkpointer=...)`. `InMemorySaver` keeps saves until the program ends.
3. A thread is one saved state. Pass its id as `{'configurable': {'thread_id': ...}}` on every `invoke()`.
4. `get_state(config).values` reads a thread's state without running anything. A new thread's values are `{}`.
5. The input goes on top of the saved state, through the reducers, by the same rules as always.

**Tomorrow:** saves that survive when the program stops.
