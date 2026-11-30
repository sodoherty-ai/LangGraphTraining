# Day 3: Saves and questions inside subgraphs

**Today:** what a checkpointer keeps for a subgraph, what happens when a subgraph asks a question with `interrupt()`, and how a subgraph can remember from one run to the next.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week11_subgraphs/day3_saves_and_questions
```

You'll need days 1 and 2, week 6's checkpointers and threads, and week 7's `interrupt()` and `Command(resume=...)`. Today needs no model.

## One checkpointer, at the top

In week 6, a checkpointer saved the game after every step, and in week 7, `interrupt()` paused a graph to ask the player a question. Both work inside subgraphs, with one rule:

**Give the checkpointer to the parent only.** Compile each subgraph with plain `compile()`. When the parent runs, its subgraphs save into the parent's checkpointer, each under a name of its own, inside the parent's thread.

| You want | Do this |
|---|---|
| saves and questions, as in weeks 6 and 7 | `compile(checkpointer=...)` on the parent, plain `compile()` on each subgraph |
| a subgraph that remembers its own state between runs | `compile(checkpointer=True)` on that subgraph |

---

## Learn: the toll bridge

**Open `demos/the_toll_bridge.py` in your editor.** A troll guards the bridge over the Hollow river. The toll is a subgraph, added as a node: count your coins, ask if you'll pay, take the toll. Run it, and answer yes:

```bash
uv run demos/the_toll_bridge.py
```

```
arrive: you reach the bridge over the Hollow river
  toll: count_coins: you have 5 coins
  (paused inside the toll, before ask_toll, toll 3)
The troll wants 3 coins. Pay? (yes/no) yes
  toll: take_toll: the troll takes 3 coins
cross: you cross to the far bank, with 2 coins left

You end up on the far bank, with 2 coins.
```

The numbered comments match these points:

1. **Only the parent has a checkpointer.** `build_toll()` ends with plain `compile()`. The subgraph saves into the parent's checkpointer, inside the parent's thread.
2. **`interrupt()` inside the subgraph pauses everything**, parent and all. The parent's `invoke()` returns with `'__interrupt__'` in its result, exactly as in week 7. The code calling the graph doesn't need to know the question came from a subgraph.
3. **`get_state(config, subgraphs=True)`** looks inside the paused subgraph. The parent's snapshot has a `.tasks` tuple, the steps it's in the middle of. With `subgraphs=True`, `.tasks[0].state` is the subgraph's own snapshot: its values, like `toll`, and its `.next` node. Without `subgraphs=True`, you'd only see where in the checkpointer to find it.
4. **Resume the parent**, with `Command(resume=answer)`, as in week 7. The subgraph carries on from its question. `count_coins` ran before the pause, and doesn't run again: you only see its line once.

Point 4 is for a subgraph added as a node. A subgraph called from a node, as on day 2, is different on one side. When the question is answered, the calling node runs again from its first line, as week 7's nodes did. The subgraph inside it still carries on from its question, but anything the node did before `invoke()` happens twice. Keep that code free of side effects, like printing or paying.

## Learn: the old sage

A subgraph forgets everything when it finishes, like any graph without a checkpointer. Usually that's what you want: each run starts fresh. Sometimes a part should remember. **Open `demos/the_old_sage.py`.** The old sage on the hill remembers each visitor's questions. Run it:

```bash
uv run demos/the_old_sage.py
```

```
Ada asks: Where does the north road go?
  The sage: A new face! Sit, and ask me again another day.
Ada asks: Is the Watchtower safe?
  The sage: Welcome back. Last time you asked: Where does the north road go?
Bram asks: Where can I buy rope?
  The sage: A new face! Sit, and ask me again another day.
Ada asks: What lives in the Hedge Maze?
  The sage: Welcome back. Last time you asked: Is the Watchtower safe?
```

1. **`compile(checkpointer=True)`** tells the subgraph to keep its state from one run of the parent to the next. It isn't a checkpointer of its own: `True` means "use my parent's, and keep my state there".
2. **Only the new question goes in**, but the sage's `asked` list still holds the questions from earlier visits, because her state was kept.
3. **The parent's checkpointer** stores the sage's state, alongside the parent's own.
4. **Each visitor is a thread**, as in week 6, so Ada's questions and Bram's are kept apart.

`checkpointer=True` has one limit: call the subgraph only once in each run of a node. Two calls would both try to keep their state in the same place.

## Do: exercise 1, the ferry

**Open `exercises/ex1_the_ferry.py`.** The ferryman names his fare, asks if you'll pay, and rows you across. Write `ask_fare`, the question inside the ferry subgraph, and `waiting_fare()`, which looks inside the paused ferry for the fare.

```bash
uv run pytest -k ex1
```

```bash
uv run exercises/ex1_the_ferry.py
```

## Do: exercise 2, the parrot

**Open `exercises/ex2_the_parrot.py`.** The pet shop's parrot repeats every word a customer has taught it. Write `build_parrot()`, so it remembers, and `visit_parrot`, the node that calls it.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_parrot.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. Give the checkpointer to the parent only. Subgraphs save into it, inside the parent's thread.
2. `interrupt()` in a subgraph pauses the whole run, and the parent's result has `'__interrupt__'`, as in week 7.
3. Resume the parent with `Command(resume=...)`. A subgraph added as a node carries on from its question. A node that calls a subgraph runs again from its first line.
4. `get_state(config, subgraphs=True)` shows a paused subgraph's own state, in `.tasks[0].state`.
5. `compile(checkpointer=True)` makes a subgraph keep its state between runs, for each thread.

**Tomorrow:** watching subgraphs work as it happens, with streaming, and how to lay out a project made of subgraphs.
