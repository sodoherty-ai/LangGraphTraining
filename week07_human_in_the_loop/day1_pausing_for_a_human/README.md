# Day 1: Pausing for a human

**Today:** stopping a graph partway through to ask a person something, then carrying on with their answer.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week07_human_in_the_loop/day1_pausing_for_a_human
```

Until now, a graph runs from start to end without stopping. Everything it needs has to be in the input before it starts. But some things can only be asked halfway through: a password at the bridge, or "are you sure?" just before something risky.

This week a graph learns to **pause** and wait for a person. It uses last week's checkpointer to save where it stopped, so the answer can come a second later, or the next day. Days 1 to 3 need no model, so `.env` doesn't matter and everything runs instantly.

---

## Learn: interrupt and resume

Today's lesson has two demos. The first shows a pause that works, and the second shows the error you get without a checkpointer.

### Demo 1: a pause that works

**Open `demos/troll_bridge.py` in your editor.** Run it:

```bash
uv run demos/troll_bridge.py
```

The troll asks for the password and the graph waits. Type `mellow` and press Enter:

```
  (the troll clears its throat)
The troll asks: Halt! What is the password?
Waiting at:     ('ask_password',)
The question:   Halt! What is the password?
Your answer:    mellow

Resuming:
  (the troll clears its throat)
  (the troll hears 'mellow')
The troll steps aside. You cross the bridge.
```

### Demo 2: a pause with no checkpointer

**Open `demos/forgetful_troll.py`.** It builds the same graph without a checkpointer. Run it, and type `mellow` again:

```bash
uv run demos/forgetful_troll.py
```

This one ends with an error, on purpose:

```
  (the troll clears its throat)
The troll asks: Halt! What is the password?
Your answer:    mellow
Resuming fails: Cannot use Command(resume=...) without checkpointer
```

The graph still pauses and asks. But nothing was saved when it paused, so when the answer comes there is nothing to carry on from.

The numbered comments match these points:

1. **`interrupt(value)`** stops the graph inside the node, and `invoke()` returns straight away. The value is the question. It's in the result under `'__interrupt__'`, a list of `Interrupt` objects: `result['__interrupt__'][0].value`. The value can be anything you can save, such as a string or a dict.
2. **A graph that pauses needs a checkpointer.** The pause is a save, like last week's, and the answer goes to the thread that's waiting. Without a checkpointer the graph still stops, but there's nothing to carry on from. That's the error in demo 2.
3. **The pause is saved.** `get_state(config)` shows it: `.next` is the node that's waiting, and `.interrupts` holds the question. With last week's `SqliteSaver`, the question would still be waiting after a restart.
4. **`invoke(Command(resume=answer), config)`** carries on. `interrupt()` never reads the keyboard itself: the demo asks you with `input()` once the graph has paused, and passes your answer back. The answer comes out of `interrupt()`, as if it had been a normal function call that returned it. `Command` is the same class you used in week 3, with a different job here.
5. **The node runs again from the top.** Look at the throat: it's cleared twice. LangGraph can't freeze a Python function halfway through, so on resume it runs the whole node again, and this time `interrupt()` returns the answer instead of stopping. Day 3 is about what that means for your code.

`mellow` is the troll's password. Run it again and give a different answer, and you're sent back the way you came.

## Do: exercise 1, the gatekeeper

**Open `exercises/ex1_the_gatekeeper.py`.** Write `ask_name()`, the node that asks the question, then `arrive()`, which starts a visit and returns the question, and `give_name()`, which carries on with the visitor's name.

```bash
uv run pytest -k ex1
```

Then knock on the gate:

```bash
uv run exercises/ex1_the_gatekeeper.py
```

## Learn: who is waiting?

A paused thread just sits in the checkpointer until someone answers it. A real program usually has many: one for each player, each customer, each order. Some are waiting for an answer, some have finished, and some have never started.

`get_state()` tells them apart without running anything. Last week you read `.values` from it. Today `.interrupts` matters too:

| The thread | `.next` | `.interrupts` |
|---|---|---|
| has never run | `()` | `()` |
| is waiting for an answer | the waiting node, like `('ask_password',)` | the questions, as `Interrupt` objects |
| has finished | `()` | `()` |

To answer one, resume its thread with `Command(resume=...)`. To answer them all, go through the threads and resume each one that's waiting.

## Do: exercise 2, the courier

**Open `exercises/ex2_the_courier.py`.** Parcels are waiting for signatures all over town. Write `waiting_for()`, which reads the question a customer's thread is waiting on, and `sign_all()`, which signs for everyone who's waiting.

```bash
uv run pytest -k ex2
```

Then do the round:

```bash
uv run exercises/ex2_the_courier.py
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

1. `interrupt(value)` pauses the graph inside a node. `invoke()` returns, with the value in `result['__interrupt__'][0].value`.
2. Pausing needs a checkpointer, because the pause is a save on a thread.
3. `get_state(config)` shows a waiting thread: `.next` is the node, `.interrupts` holds the question.
4. `invoke(Command(resume=answer), config)` carries on. The answer is what `interrupt()` returns.
5. On resume, the node that paused runs again from its first line.

**Tomorrow:** letting a person approve, edit or reject what the graph is about to do.
