# Day 3: Durable execution, and side effects that happen once

**Today:** a run stops part way, from an error or a power cut, and carries on from its last save instead of starting again. Then the catch: the step that was running when it stopped runs again. Make sure anything it did to the outside world, like paying gold, only happens once.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week14_reliability/day3_durable_execution
```

You'll need week 6's checkpointers, threads, `get_state()`, `SqliteSaver`, and `invoke(None, config)` to run on from a save. No model is needed today.

## Durable execution

In week 6 you saved the game after every turn, so a player could stop and come back. The same saves do a second job. A run that stops part way, because a node raised an error or the server went down, can **carry on from its last save**: the steps that finished are not run again. That's called durable execution. On a long run, like the nightly report or a quest of twenty model calls, it's the difference between losing one step and losing all of them.

You already know most of it:

- **The checkpointer saves after every step**, in the thread you name in the config.
- **`get_state(config).next`** lists the nodes still to run. After a finished run it's empty. After a run that stopped part way, it holds the node that was running.
- **`invoke(None, config)` carries on** from the last save, as it did in week 6 when you replayed from an old save.

Today adds two things: when the saves are written, and what happens to a node that was half done.

---

## Learn: the long road

**Open `demos/the_long_road.py` in your editor.** A traveller walks from town to town, one town a step, and the journey is saved in a file. With `--power-cut`, the power goes out on the way to Carrow. Run it four times, in this order:

```bash
uv run demos/the_long_road.py exit --power-cut
uv run demos/the_long_road.py exit
uv run demos/the_long_road.py sync --power-cut
uv run demos/the_long_road.py sync
```

```
$ uv run demos/the_long_road.py exit --power-cut
Setting out on a new journey, with durability='exit'.
  Walking to Ashford...
  Walking to Birchwood...
  Walking to Carrow...
  The power goes out!
$ uv run demos/the_long_road.py exit
Setting out on a new journey, with durability='exit'.
  Walking to Ashford...
  Walking to Birchwood...
  Walking to Carrow...
  Walking to Dunmore...
  Walking to Eastwick...
Journey over: Ashford, Birchwood, Carrow, Dunmore, Eastwick.
$ uv run demos/the_long_road.py sync --power-cut
Setting out on a new journey, with durability='sync'.
  Walking to Ashford...
  Walking to Birchwood...
  Walking to Carrow...
  The power goes out!
$ uv run demos/the_long_road.py sync
Carrying on from ['Ashford', 'Birchwood'], with durability='sync'.
  Walking to Carrow...
  Walking to Dunmore...
  Walking to Eastwick...
Journey over: Ashford, Birchwood, Carrow, Dunmore, Eastwick.
```

The numbered comments match these points:

1. **A real power cut.** `os._exit(1)` stops Python on the spot. Nothing gets to tidy up or save: it's what happens when a server loses power, or is killed. The power cut is in the run's `Context`, not its state, so it isn't saved with the journey.
2. **Is there a run to carry on?** `get_state(config).next` isn't empty when a saved run stopped part way.
3. **Carry on** with `invoke(None, config)`. Only the steps that hadn't finished run: with `sync`, the journey picks up at Carrow.

With `durability='exit'`, the second run found nothing saved and set out from Ashford again. With `durability='sync'`, it carried on from Birchwood.

### Durability modes

`durability=` on `invoke()` or `stream()` chooses when the saves are written:

| Mode | When it saves | After a power cut |
|---|---|---|
| `'exit'` | Only when the run ends: finished, interrupted, or stopped by an error | Everything since the start of the run is lost |
| `'async'` (the default) | After every step, in the background while the next step runs | Usually fine, but the very last step can be lost |
| `'sync'` | After every step, before the next one starts | Only the step that was running is lost |

`'exit'` is the quickest, because it writes once. `'sync'` is the safest, and costs a little time on every step. `'async'` is a middle way, and the default.

When a node raises an error, every mode gets the chance to save first, and so does pressing Ctrl+C. The modes only differ when the program has no chance to save, like a power cut. For a game where each step is a slow model call, a save is cheap by comparison, so this week uses `'sync'`.

## Do: exercise 1, the caravan

**Open `exercises/ex1_the_caravan.py`.** A caravan crosses the hills one stage a step, and sometimes an axle breaks. Write `travel()`, which starts a journey, or carries on one that stopped part way.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_caravan.py
```

```
  The caravan reaches the ford.
  The caravan reaches the pass.
  An axle breaks on the way to the inn!
  The axle is mended.
  Carrying on from the last save.
  The caravan reaches the inn.
  The caravan reaches the town.
Reached: ford, pass, inn, town.
Stages travelled: 5, counting the one that broke down.
```

`travel()` is a small function worth keeping. Every app with durable runs has one: "is there a run on this thread to carry on? If so, carry on. If not, start."

## The catch: a node can run twice

LangGraph saves **between** steps, never in the middle of a node. When a run carries on, the node that was running when it stopped starts again **from the top**. Anything it did before it stopped, it does again.

For most nodes that's fine. Asking a model the same question twice costs a little, and the second answer replaces the first. But some things can't be taken back:

- paying gold, or taking it
- sending a message or an email
- handing out loot
- writing a row to a database that someone else reads

These are called **side effects**: things a node does to the world outside the graph's state. The state is safe, because a node's update is only saved when the node finishes. The world outside isn't.

Retries do the same thing. On day 1, each retry ran the whole node again. A node that pays gold and then fails on a model call pays again on every retry.

## Learn: the bridge toll

**Open `demos/the_bridge_toll.py`.** A carter pays the toll, then the cart overturns before the node finishes. Run it:

```bash
uv run demos/the_bridge_toll.py
```

```
Without a key:
  Brin pays the toll (payment 1): 5 gold.
  The cart overturns!
  Righting the cart, and carrying on from the last save...
  Brin pays the toll (payment 2): 5 gold.
  The toll book: 10 gold paid in all.

With an idempotency key:
  Brin pays the toll (brin-tuesday:bridge toll): 5 gold.
  The cart overturns!
  Righting the cart, and carrying on from the last save...
  Already paid (brin-tuesday:bridge toll). On we go.
  The toll book: 5 gold paid in all.
```

1. **The run stopped after the payment.** The toll book is outside the graph, so the payment stayed. The node's update was never saved, so on carrying on, `cross_bridge` ran again from the top, and paid again.
2. **An idempotency key** is a name for one particular payment, made from things that are the same every time the node runs: here, the thread and the job. `runtime.execution_info.thread_id` gives the node its thread. A key made from a counter, the time or `uuid4()` is new each time, so it can't spot a repeat. That's the bug in the first journey: "payment 2" looked like a different payment.
3. **Check before you act.** If the book already has the key, skip the payment. An action that's safe to repeat like this is called **idempotent**.

Many real services take an idempotency key for you, so you send it along with the request and they ignore a repeat. When they don't, keep your own record, as the toll book does.

### Three habits for side effects

1. **Give each side effect its own node**, after the risky work. Then a model call that fails and retries never repeats a payment, because the payment is in a node that hasn't run yet.
2. **Make each one idempotent**, with a key that's the same on every run of the node. A node can still stop half way, between the payment and its return.
3. **Never cache a node with a side effect** (day 2). A cache hit skips the node, and the side effect with it.

## Do: exercise 2, the paymaster

**Open `exercises/ex2_the_paymaster.py`.** On payday, the paymaster pays each guard of the watch, and the purse string snaps half way through. Write `pay_wages()`, so that when the run carries on, nobody is paid twice.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_paymaster.py
```

```
  Paid Brin 10 gold (payday-1:Brin).
  Paid Wren 10 gold (payday-1:Wren).
  The purse string snaps!
  A new purse string, and the paymaster carries on.
  Brin was already paid.
  Wren was already paid.
  Paid Oskar 10 gold (payday-1:Oskar).
  Paid Hilde 10 gold (payday-1:Hilde).
Paid out: 40 gold, for 4 guards.
```

Try changing the key to just the guard's name, and run the tests. Next week's payday, a new thread, would pay nobody.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. With a checkpointer, a run that stops part way can carry on: `get_state(config).next` shows it stopped, and `invoke(None, config)` carries on.
2. `durability=` chooses when saves are written: `'exit'`, `'async'` (the default) or `'sync'`. It matters when the program has no chance to save, like a power cut.
3. A node that was running when the run stopped starts again from the top, and so does a node that's retried.
4. A side effect, like paying gold, can happen twice. Give it its own node, and make it idempotent with a key built from the thread and the job.
5. Check the key before acting, and never cache a node with a side effect.

**Tomorrow:** the Functional API. The same durable runs, written as plain Python functions with `@entrypoint` and `@task`.
