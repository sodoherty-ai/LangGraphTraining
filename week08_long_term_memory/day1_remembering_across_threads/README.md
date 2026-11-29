# Day 1: Remembering across threads

**Today:** a store, for memories that every thread can see, and how a graph's nodes use it.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week08_long_term_memory/day1_remembering_across_threads
```

In week 6 a checkpointer gave each thread its own memory. Start a new thread, and it starts empty. That's what you want for a save slot, but not for everything. If Ada stops at the inn on Monday and again on Friday, those are two separate visits (two threads), yet the innkeeper should still know her.

That kind of memory belongs to the person, not to one conversation. LangGraph keeps it in a **store**. Today needs no model, so `.env` doesn't matter and everything runs instantly.

| | Checkpointer (week 6) | Store (this week) |
|---|---|---|
| What it keeps | one thread's state, after every step | whatever you choose to put in it |
| How you find it | by `thread_id` | by namespace and key |
| A new thread sees | nothing: it starts empty | everything in the store |
| Who saves it | LangGraph, automatically | your code, with `put()` |
| Called | short-term memory | long-term memory |

---

## Learn: the store

**Open `demos/store_basics.py` in your editor.** It uses a store on its own, with no graph, so you can see how it works. Run it:

```bash
uv run demos/store_basics.py
```

```
Ada drinks: mulled wine
The item also knows its key and namespace: drink ('guests', 'ada')
Nothing saved here: None

Everything about Ada:
  room {'number': 3, 'view': 'the lake'}
  drink {'name': 'mulled wine'}
Every drink at the inn:
  ada mulled wine
  bram tea

After delete: ['drink']
Namespaces: [('guests', 'ada'), ('guests', 'bram')]
```

The numbered comments match these points:

1. **`InMemoryStore()`** keeps everything in memory, as `InMemorySaver()` did for threads. When the program ends, it's gone. The capstone uses one that saves to a file.
2. **A namespace is a tuple of strings**, like a folder path: `('guests', 'ada')`. Give each person their own, and their memories can't get mixed up.
3. **`put(namespace, key, value)`** saves a dict under a key. Putting the same namespace and key again replaces it, which is why Ada's cider became mulled wine.
4. **`get(namespace, key)`** returns an `Item`, or `None` if nothing is there. The dict you saved is in `.value`. The item also has `.key`, `.namespace`, and `.created_at` and `.updated_at` times.
5. **`search(prefix)`** returns every item in that namespace, and in any namespace inside it, like a folder and its subfolders. `('guests',)` finds both guests.
6. **`delete(namespace, key)`** removes one item. `list_namespaces()` lists the namespaces that have something in them.

**The store doesn't check what you save.** The value must be a dict (a bare string or list fails with a confusing `ValueError`), but nothing inside it is checked. Save `{'drinks': ['cider', 'tea']}`, then `{'drinks': 'cider'}` under the same key, and the store quietly replaces the list with a string. Nothing is merged and nothing complains. If your memories have a known shape, check them with a Pydantic model on the way in and out: day 3's tailor shows how.

Two things about `search()` catch people out. It returns **at most 10 items** unless you pass `limit=`, and it **doesn't promise any order**. The in-memory store happens to give them oldest first, but a store that saves to a file may give the newest first. When order matters, sort by `.created_at`.

## Do: exercise 1, the guestbook

**Open `exercises/ex1_the_guestbook.py`.** The Lantern Inn's guestbook: write `sign()`, `read_guestbook()` and `tear_out()`. Each one's instructions are in its docstring.

Every entry in the guestbook needs a key of its own. Put two entries under the same key, and the second replaces the first, as Ada's cider became mulled wine. You don't want to invent a name for every entry, so let Python make one up. `uuid4()`, from Python's built-in `uuid` module, makes a random id like `'3f2b8c1e-9d4a-4e6f-b7a0-5c1d2e3f4a5b'`. It's so long and so random that two of them are never the same in practice. A key must be a string, so wrap it in `str()`:

```python
from uuid import uuid4

store.put(('guestbook',), str(uuid4()), {'guest': 'Ada', 'message': 'Lovely fire!'})
```

You'll use `str(uuid4())` all week, whenever a memory is one of many, like a guestbook entry or a fact about someone.

```bash
uv run pytest -k ex1
```

Then read the guestbook:

```bash
uv run exercises/ex1_the_guestbook.py
```

## Learn: a store in a graph

**Open `demos/innkeeper.py` in your editor.** The innkeeper counts each guest's visits. Every visit is a new thread, but the store is shared by all of them. Run it:

```bash
uv run demos/innkeeper.py
```

```
ada-monday      saved before: {}  ->  Welcome to the Lantern Inn, Ada!
ada-tuesday     saved before: {}  ->  Back again, Ada? That makes 2 visits.
bram-tuesday    saved before: {}  ->  Welcome to the Lantern Inn, Bram!
ada-friday      saved before: {}  ->  Back again, Ada? That makes 3 visits.

What the inn remembers:
  ('guests', 'ada') visits {'count': 3}
  ('guests', 'bram') visits {'count': 1}
```

The numbered comments match these points:

1. **Who the guest is comes in the context**, as in week 4. The thread changes every visit, but the guest doesn't, so the guest's name picks out their memories. In a real app this would be a user id.
2. **`compile(store=store)`** gives the graph a store, alongside its checkpointer. They do different jobs, and most graphs that use a store have both.
3. **`runtime.store`** is that store, inside any node. It's on the same `runtime` as `runtime.context`.
4. **Nothing goes into the store by itself.** The checkpointer saves state after every step, but the store only holds what a node `put()`s there. You decide what's worth remembering.
5. **Each new thread starts empty** (`saved before: {}`), yet the count keeps going up. The store doesn't care which thread is running.

After the run, `graph.store` is the same store, so code outside the graph can read it too.

## Do: exercise 2, the two travellers

**Open `exercises/ex2_the_two_travellers.py`.** Two travellers pass through again and again. Each tells the innkeeper their usual order once, and from then on it's remembered, on every visit. Write `traveller_namespace()`, the `serve` node, `forget()` and `build_graph()`.

```bash
uv run pytest -k ex2
```

Then play the innkeeper's two regulars. Order something as Ada, then come back as Bram, then as Ada again with an empty order:

```bash
uv run exercises/ex2_the_two_travellers.py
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

1. A checkpointer remembers one thread. A store remembers across every thread: long-term memory.
2. Items live under a namespace (a tuple, like a folder path) and a key. Give each person their own namespace.
3. `put()`, `get()`, `search()` and `delete()`. `search()` returns at most 10 items unless you pass `limit=`, in no promised order.
4. `compile(store=...)` gives every node `runtime.store`. Who the memories belong to usually comes in the context.
5. The store only holds what your code puts there.

**Tomorrow:** finding memories by what they mean, not just by their key.
