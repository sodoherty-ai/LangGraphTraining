# Day 2: Caching and timeouts

**Today:** remember answers you've already worked out, with a cache, so a slow node doesn't do the same work twice. Then give up on work that takes too long, with a timeout, and pair it with yesterday's retries and error handlers.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week14_reliability/day2_caching_and_timeouts
```

You'll need yesterday's `RetryPolicy` and error handlers, and week 9's async nodes and `ainvoke()`. Exercise 2 needs a model in `.env`. The tests use fakes.

## Slow is a kind of broken

Yesterday was about calls that fail. Today is about calls that are slow. A player waiting twenty seconds for an answer they got a minute ago has a worse game than one who gets an error. So there are two tools today:

- **A cache.** If a node has already worked out an answer for the same input, hand back the saved answer at once.
- **A timeout.** If a node takes longer than it should, stop waiting, and try again or fall back.

---

## Learn: the map room

**Open `demos/the_map_room.py` in your editor.** Travellers ask the map-maker for the way between two places. Working out a route takes a second, but the way from the gate to the tower is the same whoever asks. Run it:

```bash
uv run demos/the_map_room.py
```

```
  Brin, gate to tower: north to the wood, east to the ruins, north to the crypt, then east (worked out, 1.0s)
  Wren, gate to tower: north to the wood, east to the ruins, north to the crypt, then east (from the cache, 0.0s)
  Brin, gate to ruins: north to the wood, then east (worked out, 1.0s)
  ... 2 seconds later ...
  Oskar, gate to tower: north to the wood, east to the ruins, north to the crypt, then east (worked out, 1.0s)
```

The numbered comments match these points:

1. **Two parts: a policy and a cache.** `add_node(..., cache_policy=CachePolicy(...))` says this node's answers can be saved. `compile(cache=InMemoryCache())` gives the graph somewhere to save them. Leave out the cache, and the policy does nothing, without a word of warning.
2. **The key decides what counts as "the same".** Before the node runs, LangGraph calls `key_func` with the node's input. If an answer is saved under that key, the node doesn't run, and the saved update is used instead. `route_key` builds the key from the start and the goal, and leaves out the traveller, so Wren gets the route Brin asked for. With no `key_func`, the key is the node's whole input, traveller included, and Wren would wait a second for nothing.
3. **You can see a cache hit.** With `stream_mode='updates'`, a cached update comes with `'__metadata__': {'cached': True}`. The state gets the same update either way.
4. **`ttl` is how long to keep an answer**, in seconds. After `KEEP_SECONDS`, Oskar's route is worked out again. Without a `ttl`, an answer is kept for as long as the cache lives.

### What to cache, and what not to

A cached node doesn't run, so anything else it would have done doesn't happen either. That makes the rules simple:

| Cache it | Don't cache it |
|---|---|
| A lookup whose answer won't change soon, like a rule in the rulebook | A node with a side effect, like paying gold or sending a message |
| A slow, costly call that's often asked the same thing | A node that should give a fresh answer each time, like a dice roll |
| A model call where the same question deserves the same answer | Anything whose answer depends on something you left out of the key |

That last one is the trap. Leave something out of the key that the answer depends on, and players get each other's answers. Put in something it doesn't depend on, like the traveller, and the cache rarely hits. The key should hold exactly what the answer depends on.

`InMemoryCache` lives as long as your program, and is lost when it stops. `langgraph.cache.sqlite` has `SqliteCache`, which keeps answers in a file, across runs.

## Do: exercise 1, the herbalist

**Open `exercises/ex1_the_herbalist.py`.** Customers ask the herbalist what a herb is good for, and each look in her herbal takes half a second. Write `herb_key()`, then `build_graph()` with a cache.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_herbalist.py
```

```
  Mint settles the stomach, Brin.
  Sage sharpens the memory, Wren.
  Mint settles the stomach, Aunt Hilde.
  Sage sharpens the memory, Oskar.
  Sorry, Marta, I don't sell nightshade.
5 customers, 3 looks in the herbal, 1.5 seconds.
```

Notice that only the look-up is cached. Each customer still gets their own reply from `serve`, with their name in it, because `serve` isn't cached.

## Learn: the slow oracle

**Open `demos/the_slow_oracle.py`.** The oracle ponders before she answers. Sometimes she ponders for three seconds, and the node only gives her one. Run it:

```bash
uv run demos/the_slow_oracle.py
```

```
1. A quick answer:
  Attempt 1: the oracle ponders for 0.2 seconds...
  "Yes, but not today." (0.2s)

2. Too slow, then quick:
  Attempt 1: the oracle ponders for 3 seconds...
  Attempt 2: the oracle ponders for 0.2 seconds...
  "Yes, but not today." (1.3s)

3. Too slow, twice:
  Attempt 1: the oracle ponders for 3 seconds...
  Attempt 2: the oracle ponders for 3 seconds...
  Gave up: NodeTimeoutError
  "The oracle is silent. Ask again tomorrow." (2.1s)
```

1. **Timeouts need an async node.** `add_node(..., timeout=1.0)` stops the node after a second, by cancelling it at its next `await`. Python can't safely stop ordinary code part way through, so a timeout on a normal `def` node fails with a `ValueError` saying so.
2. **A timeout works with yesterday's tools.** When the time runs out, the node fails with a `NodeTimeoutError`. The default `retry_on` retries it, so attempt 2 begins. When the tries run out, the error handler runs. That's the whole pattern: a time limit on each try, a few tries, then a fallback.
3. **Run it with `ainvoke()`**, as in week 9. Run a graph with an async node through plain `invoke()`, and the node fails before it starts. Here the error handler would catch that and answer politely, which is one more reason handlers should always say what went wrong.

`timeout=` also takes a `TimeoutPolicy`, with `run_timeout` for the whole attempt, like the number above, and `idle_timeout`, which only gives up when a node stops making progress, such as a streaming model that stops sending tokens. A plain number is enough for most nodes.

### Timeouts in ordinary code

If your nodes aren't async, the model classes have timeouts of their own, in seconds. They work in plain code, and they raise an error that your retry policy can catch:

```python
ChatAnthropic(model=..., timeout=30)
ChatOpenAI(model=..., timeout=30)
ChatOllama(model=..., client_kwargs={'timeout': 30})
```

A model's timeout limits one request. A node's timeout limits the whole node, which might make several calls.

**Choose a timeout from real runs.** A local model can take ten seconds or more on its first call, while it loads. Too short a timeout gives up on answers that were nearly there, and each retry starts from scratch.

## Do: exercise 2, the oracle

**Open `exercises/ex2_the_oracle.py`.** Now the oracle is a model. Write `consult()`, an async node that awaits the model, then `build_graph()` with a timeout, a retry policy and an error handler.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_oracle.py
```

```
You ask: Will the harvest be good this year?
The oracle: The moon whispers of a bountiful yield, yet the stars hum a dirge for the earth's weary bones.

You ask: Where did I leave my rusty key?
The oracle: Beneath the whispering willow, where shadows dance with forgotten time.
```

That was `qwen3:8b`. Your oracle will be just as mysterious, in other words. `TIMEOUT` is 30 seconds, plenty for most models. Then set it to `1.0` and run it again, to watch the oracle fall silent.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. `cache_policy=CachePolicy(...)` on a node, and `compile(cache=InMemoryCache())`, let a node skip work it has already done.
2. `key_func` decides what counts as the same input. The key should hold exactly what the answer depends on.
3. `ttl` sets how long an answer is kept. Never cache a node with a side effect, or one that should give a fresh answer each time.
4. `timeout=` stops an async node that takes too long. The `NodeTimeoutError` is retried by default, and the error handler catches the last one.
5. In ordinary code, use the model class's own timeout setting instead.

**Tomorrow:** the server crashes in the middle of a run. Pick up where it stopped, and make sure nothing happens twice.
