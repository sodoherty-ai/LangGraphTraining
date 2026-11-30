# Day 2: Saving to disk

**Today:** saves that are still there after the program stops, in a SQLite file.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week06_persistence/day2_saving_to_disk
```

Yesterday's `InMemorySaver` forgets everything when the program ends. That's fine for tests, but a game needs saves that last. LangGraph has checkpointers that save to a database instead, and the simplest is **SQLite**: a whole database in one ordinary file, built into Python. There's no server to install.

---

## Learn: SqliteSaver

**Open `demos/visits.py` in your editor.** Run it twice:

```bash
uv run demos/visits.py
uv run demos/visits.py
```

```
Innkeeper: Welcome, stranger.
Threads in the file: ['tam']
Innkeeper: Welcome back! That makes 2 visits.
Threads in the file: ['tam']
```

The second run remembered the first. Look in the day's folder: there's a new file, `visits.sqlite`, holding the saves. Delete it, and the innkeeper forgets Tam. (Git ignores `.sqlite` files, so saves never end up in a commit.)

The numbered comments match these points:

1. **`sqlite3.connect(path, check_same_thread=False)`** opens the file, or creates it. `check_same_thread=False` lets LangGraph save from a different thread of your program than the one that opened the file, which it sometimes does. **`SqliteSaver(connection)`** is the checkpointer.
2. **The graph doesn't change.** `build_graph()` takes any checkpointer, so tests can pass an `InMemorySaver` and the game can pass a `SqliteSaver`. That's the same idea as passing the model in the context in week 4.
3. **`checkpointer.list(None)`** gives every save in the file, from every thread. Each one has a `.config`, which holds its `thread_id`. A thread has many saves (one after every step), so the demo collects the ids in a set.

## Do: exercise 1, the moneylender's ledger

**Open `exercises/ex1_the_ledger.py`.** The graph is done. Write `open_ledger()`, which returns a `SqliteSaver` for a file, and `lend()`, which runs the graph on the borrower's thread.

```bash
uv run pytest -k ex1
```

The tests save into a temporary folder, so they never touch your own files. One of them opens a **second** saver on the same file, as if the program had restarted, and checks the debts are still there.

Then lend Tam some gold. Run it twice:

```bash
uv run exercises/ex1_the_ledger.py
```

## Learn: what a checkpointer can save

A checkpointer turns the state into bytes to store it, and back again to load it. That works for strings, numbers, lists, dicts, messages, dataclasses and Pydantic models: everything you've put in a state so far. It doesn't work for things that only make sense while the program runs, like an open file or a model object.

That's one more reason the model goes in the **context**, not the state. The context is passed fresh on every `invoke()`, and it's never saved. The state is the game. The context is the equipment you play it with.

Other checkpointers work the same way. `PostgresSaver`, from the `langgraph-checkpoint-postgres` package, saves to a PostgreSQL server, which is what you'd use when many people play at once. You'd change the line that makes the checkpointer, and nothing else. You'll meet it again when Lanternfell goes online.

## Do: exercise 2, the guest book

**Open `exercises/ex2_the_guest_book.py`.** Write `guests()`, which lists everyone with a thread, and `forget()`, which deletes a guest's thread with `checkpointer.delete_thread()`. Both use the checkpointer directly, without the graph.

```bash
uv run pytest -k ex2
```

Then open the guest book:

```bash
uv run exercises/ex2_the_guest_book.py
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

1. `SqliteSaver(sqlite3.connect(path, check_same_thread=False))` saves to a file, so saves survive a restart.
2. The graph doesn't change: `build_graph(checkpointer)` works with any checkpointer.
3. `checkpointer.list(None)` gives every save. Each save's `.config` holds its `thread_id`.
4. `checkpointer.delete_thread(thread_id)` forgets a whole thread.
5. The state must be plain data that can be saved. Things like the model go in the context.

**Tomorrow:** every save, not just the last one, and going back to an old one.
