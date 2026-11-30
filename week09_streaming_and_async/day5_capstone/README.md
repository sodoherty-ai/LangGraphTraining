# Day 5 capstone: live narration

**Today:** Lanternfell goes on the web. The game master's words type themselves out as they're written, the page says what the game master is doing while you wait, and week 7's questions come up as buttons.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week09_streaming_and_async/day5_capstone
```

Until now, you typed a move, and the game went quiet until the whole reply was ready. When you're done today, you'll open a web page, type `head to the crypt`, and see this happen live:

```
> head to the crypt
The game master checks the path ahead...

There is a trap in the Crypt. You will lose 6 HP. Go in anyway?  [yes] [no]
```

Press **yes**, and the game master's story types itself out, word by word. It's the same game as week 8, with the same save slots and the same innkeeper who remembers you. The terminal game still works too.

## The big idea: one stream, three kinds of news

Everything the player sees comes from **one** stream of the turn graph, with three modes, as on day 1:

| Mode | What it gives | The page shows |
|---|---|---|
| `'custom'` | news from a new node, `announce` | "The game master checks the path ahead..." |
| `'messages'` | the game master's words, as they're written | the story, typing itself out |
| `'updates'` | a question, and the end of the turn | buttons, and the reply when there's no model |

The turn graph is week 8's, `START -> play_turn -> END`. The game master is still a graph that runs **inside** `play_turn`, and it gets one new node, `announce`, just before its tools:

```mermaid
graph TD
    START([START]) --> game_master
    game_master -->|calls a tool| announce
    game_master -->|done| END([END])
    announce --> tools
    tools --> game_master
```

There's one new thing to know. Parts from a graph running inside a node only reach the outer stream if you ask for them, with **`subgraphs=True`**. Each part then has a **namespace**, `part['ns']`: empty for the turn graph's own parts, and the inner graph's path for the game master's. The game master's interrupts reach the turn graph either way, so with `subgraphs=True` a question arrives twice: once from inside, once from the turn graph. You'll keep the turn graph's. Week 11 goes much further into graphs inside graphs.

## Where the code goes

Your code goes in a new file, **`lanternfell/live.py`**, at the top of the repo. It's already there, with the web page beside it in `lanternfell/page.html`. Most of `live.py` is done for you: the game master with `announce`, the turn graph, starting or carrying on a game, undo, and the server. You write the parts marked Step 1 to Step 3. Each one's instructions are in its docstring.

It **reuses** week 8's `memory.py`, and through it weeks 5 to 7, so those capstones need to pass their tests.

## Step 1: say what's happening

Write `announce()`, a node that looks at the tools the game master is about to call, and sends a line about each with `runtime.stream_writer()`, as on day 1. `PROGRESS` has a line for every tool.

```bash
uv run pytest -k step1
```

## Step 2: the turn, as it happens

Write `turn_events()`, the heart of the game. It streams the turn graph with three modes and `subgraphs=True`, and turns each part into a simple dict for the page, like `{'kind': 'words', 'text': 'You'}`. It's day 2's herald and day 4's toll bridge in one: words from one node only, progress, a question, and the reply at the end.

```bash
uv run pytest -k step2
```

## Step 3: the web game

Write `send_turn()`, which turns those dicts into server-sent events, and the `/play` and `/answer` routes, as on day 4. Step 3's tests play through your `turn_events()`, so do step 2 first.

The routes are plain `def`, not `async def`. The saves file's checkpointer only works the ordinary way, so they use `stream()`, not `astream()`. That's fine: FastAPI runs a plain `def` route in a separate thread, much as LangGraph runs a plain node under `ainvoke()` (day 3). So players still don't wait in line for each other.

```bash
uv run pytest -k step3
```

When every test passes:

```bash
uv run pytest
```

## Play it

From the top of the repo:

```bash
cd ../..
uv run -m lanternfell.live
```

Open **http://127.0.0.1:8000** in your web browser. Pick a save slot, a name and a path, and press **Play**. The save slots are the same ones the terminal game uses, so you can carry on a game you started there.

Try a move that calls several tools, like `buy a torch, then head north`, and watch the progress lines come before the words. Walk towards the Crypt to get a question. Leave a question unanswered, stop the server with **Ctrl+C**, start it again, and press **Play** on the same slot: the question is still waiting.

Without a model in `.env`, the game still works with week 3's plain commands, like `go north`. The replies arrive in one piece, because there's no model to stream.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **A map in the page.** Add the hero's room to the data of the `done` event in `finished()`, and draw the map in `page.html`, with the current room picked out.
2. **Dice you can see.** Give a tool a `stream_writer` of its own: `runtime.stream_writer(...)` works inside a tool too, through its `ToolRuntime`. Make `search` send the dice roll as it happens.
3. **Async all the way.** Swap the saves for `AsyncSqliteSaver` from `langgraph.checkpoint.sqlite.aio`, and make the routes `async def` with `astream()`. You'll need to open it inside an async function, so look up FastAPI's `lifespan`.

## This week you learned

1. Stream modes give different views of a run: whole states, updates, your own news, a model's words. A list of modes gets several from one run, and `version='v2'` labels each part.
2. `runtime.stream_writer()` sends news from inside a node, the moment it's written.
3. `'messages'` streams a model's words from any node, with no change to the node. Check `metadata['langgraph_node']` to keep only the words the player should see.
4. Async nodes, `ainvoke()`, `astream()` and `asyncio.gather()` let one program wait on many things at once. Never block inside `async def`.
5. FastAPI streams events to a browser with `EventSourceResponse`. An interrupt over the web is two requests: one until the question, one to resume.
6. `subgraphs=True` passes on the parts of a graph that runs inside a node, each with its namespace.

**Next week:** Lanternfell has players, and players have questions. You'll build a rules expert that answers them from the rulebook, with sources, and says so when it doesn't know.
