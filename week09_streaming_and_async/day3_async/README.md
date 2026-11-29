# Day 3: Async

**Today:** async nodes and graphs, so one program can look after many players at once, without any of them waiting in line.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week09_streaming_and_async/day3_async
```

Most of the time a game master spends is **waiting**: for the model to reply, for a file, for the network. When one program serves many players, as a web server does tomorrow, that waiting adds up. If the server waits for Ada's reply before it even starts on Bram's, Bram waits twice as long.

**Async** is Python's way of saying "while I wait for this, get on with something else". It's built into Python as `asyncio`, and LangGraph supports it all the way through: async nodes, and async versions of `invoke()` and `stream()`.

You need three new words:

| Word | What it means |
|---|---|
| `async def` | a function that can pause while it waits. Calling it doesn't run it yet: it gives back something to **await** |
| `await` | "wait for this, and let other work run in the meantime". Only allowed inside `async def` |
| `asyncio.run(...)` | starts async code from ordinary code, and waits until it's finished |

---

## Learn: the busy kitchen

**Open `demos/the_busy_kitchen.py` in your editor.** Three guests order at once, and each dish takes a second. Run it:

```bash
uv run demos/the_busy_kitchen.py
```

```
One after another, with invoke():
  Served stew for Ada
  Served stew for Bram
  Served stew for Wren
  Took 3.0 seconds

All at once, with async nodes and ainvoke():
  Served stew for Ada
  Served stew for Bram
  Served stew for Wren
  Took 1.0 seconds
```

Same graph, same dishes, a third of the time. The numbered comments match these points:

1. **An async node** is written with `async def`, and `await`s the slow part. `await asyncio.sleep(1)` waits a second the async way: while this dish simmers, Python starts the next one.
2. **`graph.ainvoke()`** is the async `invoke()`. Calling it starts nothing yet: it gives back something to await. **`asyncio.gather(...)`** runs all of them at once, and waits until every one is done. It gives back the results in the same order you passed them in.
3. **`asyncio.run()`** is the bridge from ordinary code into async code. You call it once, at the edge of your program.

Every sync method has an async twin with an `a` in front: `ainvoke()`, `astream()`, and on a model, `model.ainvoke()`. A graph with an async node must be run with the async ones: `invoke()` on it raises a `TypeError` that says so. The other way round is fine: a plain `def` node still works in a graph you run with `ainvoke()`, because LangGraph runs it in a separate thread.

### The one rule: never block inside `async def`

**Open `demos/the_sleepy_cook.py`.** It's the same kitchen, all at once, but the node is `async def` and calls the ordinary `time.sleep()`. It's meant to go wrong. Run it:

```bash
uv run demos/the_sleepy_cook.py
```

```
All at once, but the async node calls time.sleep():
  Served stew for Ada
  Served stew for Bram
  Served stew for Wren
  Took 3.0 seconds
```

Three seconds, as if there were no async at all. `time.sleep()` doesn't `await`, so it never lets anything else run: the whole kitchen stops while one cook dozes. The same goes for any slow call without `await` inside an `async def`, like `model.invoke()` instead of `await model.ainvoke()`. Inside `async def`, always use the async version.

## Do: exercise 1, the three tables

**Open `exercises/ex1_the_three_tables.py`.** Friday night, and every table orders at once. Write the async `cook` node, and `serve_all()`, which cooks every order at the same time.

```bash
uv run pytest -k ex1
```

One test times your kitchen: four dishes must take about as long as one.

Then open the kitchen:

```bash
uv run exercises/ex1_the_three_tables.py
```

## Learn: async with a model, and async streaming

**Open `demos/the_async_storyteller.py` in your editor.** It's day 2's storyteller, written the async way. Run it, and ask for a tale:

```bash
uv run demos/the_async_storyteller.py
```

It tells its tale word by word, exactly as on day 2. What changed is inside:

4. **The node is `async def`**, and calls `await runtime.context.model.ainvoke(...)`. Every chat model has `ainvoke()`, so nothing else changes.
5. **`graph.astream()`** is the async `stream()`. You loop over it with **`async for`**, which is a `for` loop that can wait between items. The stream modes, and the parts they give, are the same as before.
6. **`asyncio.run(tell_tale(...))`** runs one tale's async code from the ordinary `main()`, once per tale.

For one player at a terminal, async doesn't make anything faster: there's nothing else to do while the model writes. It pays off when one program has lots to do at once, like a web server with many players, which is tomorrow.

## Do: exercise 2, the wishing well

**Open `exercises/ex2_the_wishing_well.py`.** Write the async `whisper` node, and `listen()`, an **async generator**: an `async def` with `yield` in it, which you loop over with `async for`. It yields the well's words as they're written.

```bash
uv run pytest -k ex2
```

Then make a wish:

```bash
uv run exercises/ex2_the_wishing_well.py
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

1. Async lets one program get on with other work while it waits. It pays off when there are many things to wait for at once, like many players.
2. An async node is `async def`, and `await`s the slow parts, like `await model.ainvoke(...)`.
3. `ainvoke()` and `astream()` are the async twins of `invoke()` and `stream()`. A graph with an async node must use them. `asyncio.gather()` runs several at once.
4. Never block inside `async def`: `time.sleep()` or a sync model call stops everything else too.
5. An async generator is `async def` with `yield`, looped over with `async for`.

**Tomorrow:** the game goes on the web. A server streams the story to a browser, and asks the player questions.
