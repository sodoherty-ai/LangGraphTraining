# Day 5 capstone: survive anything

**Today:** Grafholt gets its first battle, and everything that can go wrong does. The model provider goes down, so the narrator retries, then a backup model takes over. The rulebook is looked up once, then cached. The server crashes in the middle of the fight, and again just after the loot is handed out, and the battle carries on from its last save both times, with the loot handed out once.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week14_reliability/day5_capstone
```

Here's a battle, with all the trouble switched on:

```
Ada draws a sword, and faces the Crypt Warden.

Round 1: Ada rolls a 4, plus 2 for the sword, and strikes the Crypt Warden for 6 in all. It has 9 HP left, and strikes back for 4. Ada has 16 HP left.
  (The rulebook: How does a round of a battle work?)
  (The model provider is down.)
  (The model provider is down.)
  (The model provider is down.)
  (The narrator failed: ProviderDown. The backup takes over.)
  You charge forward, your sword gleaming in the mist, and strike the Crypt Warden with a fierce blow, dealing 6 points of damage as the die rolled a 4 and the sword's bonus added 2. The Warden, now with 9 health remaining, retaliates with a powerful strike that sends you reeling, reducing your health to 16.
  ** The server crashes (round 2)! **
  ** Starting the server again, from the last save... **
Round 2: Ada rolls a 1, plus 2 for the sword, and strikes the Crypt Warden for 3 in all. It has 6 HP left, and strikes back for 4. Ada has 12 HP left.
  You charge forward, the sword in your hand glowing faintly in the mist, and strike the Crypt Warden with a roll of 1, dealing 3 points of damage thanks to your blade. The Warden, now with 6 health remaining, swings its massive arm and sends a shockwave of force that knocks you back, reducing your health to 12.
Round 3: Ada rolls a 4, plus 2 for the sword, and strikes the Crypt Warden for 6 in all. With that, the Crypt Warden falls.
  (The rulebook: What happens when a guardian falls in a battle?)
  You swing your sword, the blade gleaming in the dim light of Grafholt, and land a decisive strike that brings the Crypt Warden to its knees. The guardian collapses, its lifeless form crumbling to the ground, and you feel the weight of its treasure pressing against your palms as it falls into your possession.
  Ada takes the Warden's silver lantern.
  ** The server crashes (after the loot)! **
  ** Starting the server again, from the last save... **
  Already handed out: the Warden's silver lantern.

The battle is over: Ada won, after 3 rounds.
The treasury: ["the Warden's silver lantern"]
```

That was `qwen3:8b`, for both the narrator and the backup. Your dice and your story will be different, but the trouble comes at the same moments every time: the provider is down for the first round's three tries, the server crashes at the start of round 2, and again just after the loot. Round 2 has no `(The rulebook: ...)` line: the cache answered, even after the crash.

## The battle

A battle is a new part of Grafholt, so the rulebook has a new section, **Battles**: each round you roll a die and strike, plus 2 with a sword, then the guardian strikes back, and a fallen guardian drops its loot once. Have a look at it in `grafholt/rulebook.md`.

```mermaid
graph TD
    START([START]) --> strike
    strike --> look_up_rule
    look_up_rule --> narrate
    narrate -.->|another round| strike
    narrate -.->|the guardian fell| give_loot
    narrate -.->|the hero fell| END([END])
    give_loot --> END
```

| Part | What it does | Day |
|---|---|---|
| `strike` | rolls the dice and keeps the score, in code. Done for you | |
| `look_up_rule` | finds the rule for this round in the rulebook, cached | 2 |
| `narrate` | a model tells the round as a story: retried, then a backup, then plain facts | 1 |
| `route_after_round` | another round, the loot, or the end. Done for you | |
| `give_loot` | hands out the loot, once, with an idempotency key | 3 |
| `fight()` | runs the battle, and carries on after a crash | 3 |

The same habit as last week: code does everything code can, and the model does what only a model can. The dice, the HP and the loot are code, so they're right every time. The model only tells the story, and it's given the facts and the rule, fenced as data, so it has nothing to invent.

The dice for the whole fight are rolled before it starts, and kept in the state, in `rolls`. That's handy for the tests, which choose the dice. It's also a good habit for durable runs: a resumed run replays the same dice, instead of rolling new ones.

## Trouble, on purpose

You can't wait for a real outage to test your code, so `grafholt/chaos.py` makes trouble at moments you choose. It's done for you:

- **`FlakyModel`** wraps a real model, and makes its first few calls fail with `ProviderDown`, a kind of `ConnectionError`, as if the provider were down.
- **`Crashes`** holds a set of places, like `'round 2'`. `crash_once(place)` raises `ServerCrash` the first time it's called with one of them, like a server going down once and coming back.

`strike` calls `crash_once(f'round {n}')` at the start of each round, and the `Treasury`, which holds the loot, calls `crash_once('after the loot')` just after it hands something out. That second crash is the nasty one: the loot is given, but `give_loot` hasn't returned, so its update was never saved, and it runs again.

Teams that run real services test this way too. It's often called chaos testing: break things on purpose, at a time you choose, and check that the system survives.

## Where the code goes

Your code goes in a new file, **`grafholt/battle.py`**, at the top of the repo. It's already there, with the state, the context, `strike()`, the `Treasury`, `route_after_round()` and the prompt done for you. You write the parts marked Step 1 to Step 4, and each one's instructions are in its docstring. `battle.py` uses `rules.py` from week 10 for the rulebook, and `llm.py` for the models.

## Step 1: the rulebook, cached

Write `rule_key()` and `look_up_rule()`. The node asks the rulebook a question that depends only on how the round went: still fighting, won, or fallen. So the key is just the question. Every round of the fight asks the same one, so after the first, the cache answers, and you'll see the `(The rulebook: ...)` line only when the node really runs.

```bash
uv run pytest -k step1
```

## Step 2: the narrator, with a backup

Write `narrate()`, then its error handler, `narrate_with_backup()`, as in day 1's exercise 2: the backup model, then the plain facts from code.

One difference from day 1. `narrate` is followed by a router, `route_after_round`. After an error handler, LangGraph follows the failed node's plain edges, but doesn't run a router. So the handler returns a `Command`, as in week 3, with its update and `goto=route_after_round(state)`: it asks the router where to go, and goes there.

```bash
uv run pytest -k step2
```

## Step 3: the loot, once

Write `give_loot()`, as in day 3's exercise 2: a key from the thread and the guardian, and a check before giving.

```bash
uv run pytest -k step3
```

## Step 4: the battle, durable

Write `build_graph()`, with a cache policy on `look_up_rule`, and a retry policy and error handler on `narrate`. Then `fight()`, which runs the battle, and carries on when the server crashes, as in day 3's exercise 1, up to `MAX_RESTARTS` times. A loop like this is what a real server does when it starts up: it looks for runs that stopped part way, and carries them on.

```bash
uv run pytest -k step4
```

When every test passes:

```bash
uv run pytest
```

## Fight

From the top of the repo:

```bash
cd ../..
uv run -m grafholt.battle
```

`main()` turns all the trouble on. The backup model is `LLM_BACKUP_MODEL` from your `.env`, or your main model if that's empty. To see a different model take over, set it to another model you have, like `LLM_BACKUP_MODEL=llama3.2`. Then try changing the trouble in `main()`: more failures than `MAX_ATTEMPTS` and a backup that fails too, a crash in every round, or no trouble at all.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **Into the game.** Put a guardian in the game's Crypt, and start a battle when the hero goes in. Run the battle as a subgraph, as in week 11, with its own thread, so a crash mid-battle doesn't lose the rest of the game.
2. **A save that survives a real crash.** `fight()` uses `InMemorySaver`, so it only survives crashes inside one run of Python. Use week 6's `SqliteSaver` instead, crash with `os._exit(1)` as in day 3's long road, and carry the battle on in a new run. The treasury needs to be in a file too, or it forgets the loot.
3. **Timeouts.** Make `narrate` async, as in day 2, with a timeout, so a model that hangs gets the same treatment as one that's down.

## This week you learned

1. `RetryPolicy` chooses which errors to retry with `retry_on`, and how long to wait, with backoff and jitter. An `error_handler` runs when the tries run out: a backup model, then a plain answer from code.
2. `CachePolicy` with a `key_func`, and a cache passed to `compile()`, let a node skip work it has already done. The key holds exactly what the answer depends on.
3. Timeouts stop async nodes that take too long, and work with retries and error handlers.
4. With a checkpointer, a run that stops part way carries on from its last save. `durability=` chooses when the saves are written.
5. A node can run twice, so side effects get their own node and an idempotency key. The Functional API, `@entrypoint` and `@task`, gives the same durable runs as plain Python functions.

**Next week:** observability and evaluation. You'll trace every step Grafholt takes, and prove with tests that the game master plays fair.
