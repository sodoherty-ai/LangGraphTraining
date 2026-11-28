# Day 3: Asking until it's right

**Today:** asking again when an answer doesn't make sense, and the rules for code that runs again after a resume.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week07_human_in_the_loop/day3_asking_until_its_right
```

People don't always answer the question you asked. They type `blue` when you asked for a number, or `7` when there are three doors. Today the graph learns to ask again. And on day 1 you saw something odd: the node that paused ran again from its first line when it resumed. Today you'll see why that matters, and the rules that keep it from causing trouble.

---

## Learn: asking until it makes sense

**Open `demos/doors_and_dice.py` in your editor.** Run it:

```bash
uv run demos/doors_and_dice.py
```

```
Part 1: the doors
  (choose_door starts)
Asked: Pick a door: 1, 2 or 3. | You say: blue
  (choose_door starts)
Asked: There is no door 'blue'. Pick 1, 2 or 3. | You say: 7
  (choose_door starts)
Asked: There is no door '7'. Pick 1, 2 or 3. | You say: 2
  (choose_door starts)
You open door 2

Part 1b: too many wrong answers
  (choose_door starts)
Asked: Pick a door: 1, 2 or 3. | You say: blue
  (choose_door starts)
Asked: There is no door 'blue'. Pick 1, 2 or 3. | You say: red
  (choose_door starts)
Asked: There is no door 'red'. Pick 1, 2 or 3. | You say: green
  (choose_door starts)
  (no good answer after 3 tries, so door 1)
You open door 1

Part 2: roll and ask in one node
  (rolling... 4)
Asked: You rolled a 4. Keep it?
  (rolling... 6)
You kept a 6

Part 3: roll in its own node
  (rolling... 2)
Asked: You rolled a 2. Keep it?
You kept a 2
```

Your dice will differ. Part 1 is about asking again. The numbered comments 1 and 2 match these points:

1. **Put `interrupt()` in a loop, with a limit.** If the answer is no good, ask again, with a question that says what was wrong. The loop returns as soon as an answer is one you can use. `for attempt in range(MAX_ATTEMPTS)` stops it after three tries, and the code after the loop decides what happens then. Here it falls back to a safe choice, door 1. Part 1b shows it.
2. **Every resume starts the node again, and the answers it already had come back in order.** Look at `(choose_door starts)`: it's printed four times. On the second run, the first `interrupt()` returns `'blue'` straight away, without stopping, because that answer is saved. The second `interrupt()` is the new one, so it stops. On the last run, all three answers are saved, and the loop gets to `'2'`.

**Why the limit matters.** It's tempting to write `while True` and ask until the answer is good. With a person typing, that's mostly harmless: they get bored and type something sensible. But the answers don't always come from a person. A script, a test or another agent can be on the other end, and if it keeps sending the same bad answer, an endless loop never stops. Every lap is another save in the checkpointer, too. So always give the loop a limit, and decide what happens when it runs out: fall back to a safe default, as the doors do, or give up cleanly, as the ferryman will.

That's how a node can have more than one `interrupt()`: LangGraph matches answers to interrupts **by their order** in the node. So the interrupts have to come in the same order every time the node runs. Don't put one inside an `if` whose answer could change between runs, such as one that depends on a dice roll or the time.

## Do: exercise 1, the ferryman

**Open `exercises/ex1_the_ferryman.py`.** The ferryman wants a proper fare: a number, and at least three coins. Write `ask_fare()`, which keeps asking until he gets one. After three bad answers he gives up and pushes off without you.

```bash
uv run pytest -k ex1
```

Then haggle with him:

```bash
uv run exercises/ex1_the_ferryman.py
```

## Learn: code that runs again

Look at parts 2 and 3 of the demo output. Comments 3 and 4 match these points:

3. **Code before an `interrupt()` runs again on resume.** In part 2, the dice is rolled, you're asked about a 4, and on resume the node starts again and rolls a 6. You kept a dice you were never shown. (If your two rolls matched, run the demo again.)
4. **Do it in a node of its own, before the one that asks.** In part 3, `roll` finishes and its result is saved in the state, like every node's. Resuming only runs `ask_to_keep` again, and it reads the saved roll. Nothing is rolled twice.

This matters most for things that can't be taken back, or that cost money:

- charging a payment, sending a message, or writing to a file or database
- calling a model, which costs money and gives a different answer each time
- rolling dice, or anything else random

Three rules keep you safe:

| Rule | Why |
|---|---|
| Do side effects in a node before the one that asks, or after the `interrupt()` | Code before the `interrupt()` in the same node runs again on every resume |
| Keep the interrupts in a node in the same order every time | Answers are matched to interrupts by their order |
| Don't wrap `interrupt()` in `try` / `except Exception` | `interrupt()` works by raising an exception, so catching every exception swallows the pause |

The third rule is easy to break by accident. `interrupt()` stops the node by raising `GraphInterrupt`, which LangGraph catches outside your node. An `except Exception:` around it catches it first, and the graph never pauses. If you need a `try` in a node that asks, catch only the errors you expect, like `except ValueError:`.

## Do: exercise 2, fix the merchant

**Open `exercises/ex2_fix_the_merchant.py`.** The merchant's old node, `old_sell()`, takes the payment and then asks. Every resume runs it again, so customers pay twice, even when they say no. Rebuild it as two nodes: `confirm()`, which asks and chooses where to go, and `take_payment()`, which only runs after a yes.

```bash
uv run pytest -k ex2
```

Then sell some swords:

```bash
uv run exercises/ex2_fix_the_merchant.py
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

1. Put `interrupt()` in a loop to keep asking until the answer is one you can use. Give the loop a limit, and decide what happens when it runs out.
2. On resume, the node runs from the top, and saved answers come back in the order the interrupts were asked.
3. Code before an `interrupt()` runs again on every resume. Put side effects in their own node, or after the `interrupt()`.
4. Keep a node's interrupts in the same order on every run.
5. Don't catch `interrupt()` with `except Exception`. It works by raising an exception.

**Tomorrow:** agents that ask before they act, and breakpoints for debugging.
