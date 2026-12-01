# Day 1: Retries and fallbacks

**Today:** choose which errors are worth another try, and how long to wait between tries. Then decide what happens when every try fails, with an error handler: a backup model, or a plain answer from code.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week14_reliability/day1_retries_and_fallbacks
```

You'll need week 4's `RetryPolicy` (day 4) and `Context` with `Runtime`. Exercise 2 needs a model in `.env`. The tests use fakes.

## Things go wrong

In week 4 you gave every node that calls a model `RetryPolicy(max_attempts=3, initial_interval=0.1)`, and moved on. That's fine while you're the only player. Once other people play, the model provider will have bad minutes: a dropped connection, a busy server, a "too many requests" error. This week, Grafholt learns to carry on through all of it.

Errors come in two kinds, and they need different answers:

- **Errors that pass.** The connection dropped, the server was busy, the provider said "too many requests" (error 429) or had a fault of its own (an error in the 500s). Wait a moment and try again, and it usually works.
- **Errors that don't.** A bug in your code, like a `KeyError`. A bad API key (error 401). A request the provider refuses. Trying again gets the same error, only slower.

So a good retry policy answers three questions: which errors to retry, how long to wait, and what to do when the tries run out.

---

## Learn: the raven post

**Open `demos/the_raven_post.py` in your editor.** A raven carries a letter from Grafholt to the mill on the Hollow river. Storms turn it back, but storms pass. A letter with no address can never be delivered, however long you wait. Run it:

```bash
uv run demos/the_raven_post.py
```

```
1. Two storms, then fair weather:
  Attempt 1, 0.0s after the first: a storm turns the raven back.
  Attempt 2, 0.5s after the first: a storm turns the raven back.
  Attempt 3, 1.5s after the first: the raven sets off, and the letter arrives.
  Delivered by: raven

2. A storm that never ends:
  Attempt 1, 0.0s after the first: a storm turns the raven back.
  Attempt 2, 0.5s after the first: a storm turns the raven back.
  Attempt 3, 1.5s after the first: a storm turns the raven back.
  The ravens stay home. A rider takes the letter instead.
  Delivered by: rider

3. A letter with no address:
  Attempt 1, 0.0s after the first: the letter has no address.
  Not sent: no address on the letter. The letter goes back to the sender.
  Delivered by: nobody
```

The numbered comments match these points:

1. **`retry_on` chooses which errors to retry.** It can be an error class, a tuple of classes, or a function that takes the error and returns `True` to retry. Here, `worth_retrying()` says yes to a `StormError` only, so the letter with no address fails at once, on attempt 1.
2. **The waits grow.** `initial_interval=0.5` waits half a second before attempt 2. `backoff_factor=2.0` doubles the wait each time, so attempt 3 comes a second after attempt 2. `max_interval` caps the wait (128 seconds by default), and `max_attempts=3` counts every attempt, the first one included. The demo turns `jitter` off so the times are the same each run. It's on by default, and you'll see why below.
3. **A node can see which attempt it's on.** `runtime.execution_info.node_attempt` is 1, then 2, then 3, and `node_first_attempt_time` is when the first began. Handy for printing, as here, or for doing something different on a last try.
4. **The error handler runs when the tries run out.** `add_node(..., error_handler=send_rider)` means: if this node still fails after its retries, or fails with an error that isn't retried, call `send_rider` instead of stopping the graph with the error. It returns a state update, like any node, and the graph carries on along the failed node's edges.

### The error handler

An error handler looks like a node with one extra parameter:

```python
def send_rider(state: PostState, error: NodeError) -> dict:
```

`error.error` is the exception that stopped the node, and `error.node` is the node's name. The `NodeError` type on `error` matters: that's how LangGraph knows what to pass in, so don't leave it off. A handler can take `runtime: Runtime[Context]` too, just like a node.

**One thing to watch.** After a handler, the graph follows the failed node's plain edges, from `add_edge()`. It doesn't run a router from `add_conditional_edges()`. If the failed node is followed by a router, the handler returns a `Command` instead, as in week 3, and says where to go: `Command(update={...}, goto=route_after(state))`. You'll do this in the capstone.

An error handler catches everything, bugs included. So always let a handler **say** what went wrong, as `send_rider` does, by printing or logging the error. A handler that quietly turns every error into a cheerful answer hides your bugs from you.

### Why jitter?

Picture a hundred players whose model calls all fail in the same second, when the provider has a hiccup. Without jitter, all hundred retry half a second later, together, and again a second after that, together. Each time they hit the provider at once, and it falls over again. Jitter adds a random wait, up to a second in LangGraph, so the retries spread out. Leave it on, except in demos like this one.

### Which errors does LangGraph retry by default?

If you don't set `retry_on`, LangGraph uses its own rule:

| Error | Retried? |
|---|---|
| `ConnectionError`, and server errors in the 500s from `httpx` or `requests` | Yes |
| Errors that usually mean a bug: `ValueError`, `TypeError`, `KeyError` and other `LookupError`s, `RuntimeError`, `OSError` and a few more | No |
| Anything else, like most errors from model providers' libraries: "too many requests", but a bad API key too | Yes |

That's a sensible start. Set `retry_on` when you know better, like a tool whose errors you know.

**Retries stack up.** The Claude and OpenAI libraries also retry on their own, a couple of times, before LangGraph ever sees an error. So three LangGraph attempts can mean up to nine calls. Most of the time that's what you want. If waits get long, lower `max_attempts` on one side.

## Do: exercise 1, the ferry

**Open `exercises/ex1_the_ferry.py`.** The ferry crosses the Hollow river, unless fog or high water stops it, or the hull has a hole in it. Write `should_retry()`, then give the `cross` node a retry policy that uses it.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_ferry.py
```

```
Monday:
  Try 1: fog on the river.
  Try 2: the river is too high.
  Try 3: the ferry crosses.
  Everyone is across.
Tuesday:
  Try 1: a hole in the hull.
  The ferry stays in port today (HoleInHullError).
Wednesday:
  Try 1: thick fog.
  Try 2: thick fog.
  Try 3: thick fog.
  Try 4: thick fog.
  The ferry stays in port today (FogError).
```

With no error handler, the error from the last try comes out of `invoke()`, as it always has.

## Fall back to another model

When a provider is down, retrying for minutes leaves the player staring at a timer. A better plan is a few quick retries, then a **fallback**: another way to get an answer.

- **A backup model.** Another model, or the same model at another provider. Exercise 2 uses `get_backup_model()` from `grafholt/llm.py`, which reads `LLM_BACKUP_MODEL` from your `.env`. Leave that empty and it's the same model as your main one, which is still a fresh second try. To fall back to a different model, add a line to your `.env`, like `LLM_BACKUP_MODEL=llama3.2` (pull it with Ollama first).
- **A plain answer from code.** If the backup fails too, code writes something simple but true, so the game never stops.

The error handler is where this goes. It runs once, after the retries, so the order is: try, retry, retry, then the backup, then the plain answer.

## Do: exercise 2, the town crier

**Open `exercises/ex2_the_town_crier.py`.** The town crier, a model, turns the news into a proclamation. Today the crier has lost their voice. Write the error handler `use_backup()`, then `build_graph()`.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_town_crier.py
```

```
  The crier opens their mouth, but no sound comes out.
  The crier opens their mouth, but no sound comes out.
  The crier opens their mouth, but no sound comes out.
  The crier failed (ConnectionError). The backup takes over.

Cried by: backup
Hear ye! The harvest fair is on Saturday, and there will be a delightful pie contest to enjoy! Plus, the bridge is now mended, so all may cross with ease.
```

That was `qwen3:8b` as the backup. Your proclamation will be worded differently. `main()` gives the graph `UnwellCrier`, a stand-in for a provider that's down: every call fails with a `ConnectionError`. So you'll see three failed tries, then your backup model takes over.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. Some errors pass and are worth another try. Others, like bugs, never are.
2. `RetryPolicy(retry_on=...)` chooses which errors to retry: a class, a tuple of classes, or a function.
3. `initial_interval`, `backoff_factor` and `max_interval` set the waits, and jitter spreads retries out so they don't all land at once.
4. `error_handler=` on `add_node()` runs when the tries run out. Its `error` parameter is a `NodeError`, and it returns a state update, so the graph carries on along plain edges. Before a router, return a `Command`.
5. A fallback, like a backup model and then a plain answer from code, keeps the game going when a provider is down. Always let the handler say what went wrong.

**Tomorrow:** remember answers you've already worked out, with caching, and give up on calls that take too long, with timeouts.
