# Day 1: Tracing

**Today:** see inside a run. Which nodes ran, which model and tool calls they made, how long each took, and how many tokens each used. Then save every run to a file, and read it back later to find what was slow and what went wrong.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week15_evals/day1_tracing
```

You'll need week 5's agent loop with `ToolNode`, and last week's retry policies and error handlers. The demo and exercise 1 need a model in `.env`. The tests use fakes.

## You can't fix what you can't see

Grafholt has grown. One turn of the game can call a model three times, run four tools and pass through a dozen nodes. When a player says "the game master was slow" or "it said I had a sword I never bought", printing the final answer doesn't tell you why. You need to see every step.

That's what a **trace** is: a record of one run, as a tree. The whole run is at the top. Under it are the nodes that ran, and under each node, the model calls and tool calls it made. Each piece of the tree is called a **span**, and each span knows how long it took, what went in, what came out, and whether it failed.

This week is about **observability**, seeing what your app does, and **evaluation**, checking that what it does is right. Today is the seeing. The rest of the week is the checking.

---

## Learn: the librarian

**Open `demos/the_librarian.py` in your editor.** The librarian, a model with a `find_book` tool, helps two visitors. A `Tracer` watches both visits. Run it:

```bash
uv run demos/the_librarian.py
```

```
Brin: Where is Herbs of the Whispering Wood?
Librarian: The book *Herbs of the Whispering Wood* is on shelf 3, by the window.

Wren: Do you have Pie Wars?
Librarian: I'm sorry, but "Pie Wars" isn't in the library. Would you like help finding something else?

library visit (1.46s, 467 tokens)
  librarian (1.17s, 213 tokens)
    model: qwen3:8b (1.17s, 213 tokens)
      last message in: {"type": "human", "text": "Where is Herbs of the Whisperi...
      out: {"type": "ai", "text": "", "tool_calls": [{"name": "find_...
  tools (0.00s)
    tool: find_book (0.00s)
      in:  {"title": "Herbs of the Whispering Wood"}
      out: "shelf 3, by the window"
  librarian (0.29s, 254 tokens)
    model: qwen3:8b (0.29s, 254 tokens)
      last message in: {"type": "tool", "text": "shelf 3, by the window"}
      out: {"type": "ai", "text": "The book *Herbs of the Whispering...
library visit (0.58s, 448 tokens)
  librarian (0.27s, 204 tokens)
    model: qwen3:8b (0.27s, 204 tokens)
      last message in: {"type": "human", "text": "Do you have Pie Wars?"}
      out: {"type": "ai", "text": "", "tool_calls": [{"name": "find_...
  tools (0.00s)
    tool: find_book (0.00s)
      in:  {"title": "Pie Wars"}
      out: "not in the library"
  librarian (0.31s, 244 tokens)
    model: qwen3:8b (0.31s, 244 tokens)
      last message in: {"type": "tool", "text": "not in the library"}
      out: {"type": "ai", "text": "I'm sorry, but \"Pie Wars\" isn't...

Saved 2 visits to traces.jsonl.
```

That was `qwen3:8b`. Your times, tokens and words will be different. The numbered comments match these points:

1. **A tracer is a callback handler.** `Tracer` comes from `grafholt/tracing.py`, which is done for you. Put it in the config, `{'callbacks': [tracer]}`, and LangChain tells it about every step of the run: every node, every model call and every tool call, however deep. You don't change a single node to trace it.
2. **`run_name`, `tags` and `metadata` label a run.** `run_name` names the top of the tree, here `library visit` instead of `LangGraph`. `tags` is a list of words, and `metadata` a dict, both handed down to every step. They're how you find one player's runs among thousands later.
3. **The tree shows where the time and tokens went.** Each line shows a span, how long it took, and its tokens, its own plus everything under it. Model spans show the last message the model was sent and what it said back. Tool spans show what went in and what came out. Almost all the time is in the model calls, which is true of most apps like this.
4. **`save()` writes each run as one line of JSON**, to `traces.jsonl`, with all its spans. A file with one JSON object on each line is called JSON Lines, and it's easy to add to and to read back. Open it in your editor and have a look. You'll read files like it in exercise 2, and turn traces into test cases tomorrow.

### Reading a saved trace

Open `traces.jsonl`, and each visit is one very long line. That's on purpose: in JSON Lines, one line is one record. A program can add a visit to the end without reading the rest of the file, and read the visits back one line at a time, even from a file with a million of them. Spread a record over several lines, and that stops working.

So the file stays as it is, and you read it with a viewer instead. **Open `demos/show_traces.py`.** It reads the visits back with `load_traces()`, and `Tracer.from_saved()` turns each one into a tree again:

```bash
uv run demos/show_traces.py
```

```
Metadata: {'visitor': 'Brin'}
Asked: Where is Herbs of the Whispering Wood?
library visit (1.46s, 467 tokens)
  librarian (1.17s, 213 tokens)
    model: qwen3:8b (1.17s, 213 tokens)
      last message in: {"type": "human", "text": "Where is Herbs of the Whisperi...
      out: {"type": "ai", "text": "", "tool_calls": [{"name": "find_...
  tools (0.00s)
    tool: find_book (0.00s)
      in:  {"title": "Herbs of the Whispering Wood"}
      out: "shelf 3, by the window"
  librarian (0.29s, 254 tokens)
    model: qwen3:8b (0.29s, 254 tokens)
      last message in: {"type": "tool", "text": "shelf 3, by the window"}
      out: {"type": "ai", "text": "The book *Herbs of the Whispering...
Answer: The book *Herbs of the Whispering Wood* is on shelf 3, by the window.

Metadata: {'visitor': 'Wren'}
...
```

To see every field of every span instead, there's a handy command-line tool called `jq`. `jq . traces.jsonl` prints each record with indents and colours, without changing the file. It's a separate install, from [jqlang.org](https://jqlang.org), and you don't need it for the course.

### How a tracer hears every step

When you pass `callbacks` in the config, LangGraph hands them down to everything the run touches, the way it hands down `context`. As each step starts and ends, LangChain calls a method on each callback handler. A handler is a class based on `BaseCallbackHandler`, from `langchain_core.callbacks`, and it writes only the methods it cares about:

| Method | Called when |
|---|---|
| `on_chain_start`, `on_chain_end`, `on_chain_error` | the graph, or a node, starts, finishes or fails |
| `on_chat_model_start` | a chat model is about to be called |
| `on_llm_end`, `on_llm_error` | a model call finishes or fails |
| `on_tool_start`, `on_tool_end`, `on_tool_error` | a tool starts, finishes or fails |

Each call comes with a `run_id`, and a `parent_run_id` saying which step it's part of. That's how `Tracer` builds its tree. The model's half is named `on_llm_end`, not `on_chat_model_end`, because one method serves every kind of model.

`grafholt/tracing.py` is about 250 lines, and you don't need to change it. Read it when you're curious: most of it is the table above.

## Do: exercise 1, the tally

**Open `exercises/ex1_the_tally.py`.** The innkeeper of the Lantern Inn, a model with a `room_price` tool, tells guests what a stay costs. The inn's owner wants to know what the innkeeper costs. Write `Tally`, a callback handler of your own that counts model calls, tool calls and tokens.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_tally.py
```

```
Guest: What does a room cost for two nights?
Innkeeper: A room for two nights costs 6 gold pieces.

Guest: And for a whole week?
Innkeeper: A week's stay will cost you 21 gold pieces.

Tally: 4 model calls, 2 tool calls (room_price, room_price), 931 tokens
```

That was `qwen3:8b`. A tally like this, kept for every player, is how you'd notice that one feature costs ten times what the others do.

## Reading traces later

A tracer that prints is handy while you build. Once other people play, nobody's watching the terminal, so traces go to a file, or to a service, and you read them later: when a player complains, or each morning, to see what was slow and what failed.

Retries and error handlers show up in traces too. Each attempt of a retried node is a span of its own, so a node that failed twice and then worked shows up three times, two of them failed. An error handler shows up as a span named after the node, like `__error_handler__ring_bell`. You'll see both in exercise 2.

## Do: exercise 2, the night watch

**Open `exercises/ex2_the_night_watch.py`.** Each night a watchman walks the walls, checks the gate and rings the bell. Some nights the lock sticks and the bell rope snaps. Label each watch with the watchman's name, then write the captain's morning report from the saved traces: the slowest step, and what went wrong. No model needed.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_night_watch.py
```

```
Brin's watch, 1.9s:
  Slowest step: check_gate, 0.8s
  Went wrong: check_gate: StuckLock: the lock sticks
  Went wrong: ring_bell: SnappedRope: the bell rope snaps
Wren's watch, 0.7s:
  Slowest step: walk_walls, 0.5s
  Went wrong: nothing
```

Brin's watch takes a little longer each run, by up to a second: that's the jitter before the gate's retry, from last week. Notice that `slowest_step()` and `failed_steps()` only read plain dicts from a file. They'd work just as well on a month of traces from real players.

---

## LangSmith, if you want it

Everything this week runs on your own computer, with no account. **LangSmith** is LangChain's tracing and evaluation service, and it does the same job as `Tracer`, on a website, with no code at all. It's optional: skip this section if you like, and nothing else this week needs it.

To try it, make an account at [smith.langchain.com](https://smith.langchain.com), create an API key in its settings, and add three lines to your `.env`:

```
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your key
LANGSMITH_PROJECT=grafholt
```

Then run the demo again. Every run now appears in the `grafholt` project on the website, as a tree like the one `Tracer` printed, with each message in full, the tokens, the times, and the `run_name`, tags and metadata to search by. The LangChain libraries see `LANGSMITH_TRACING=true` and send the traces themselves, so you don't change a line of code. Comment the lines out again to stop.

One catch: the libraries check these settings the first time a run starts. `get_model()` loads your `.env` before that, so every program that uses a model is fine. A program that never calls `get_model()`, like the night watch, needs the settings in your terminal instead, or a `load_dotenv()` at the top of `main()`.

**Traces hold your players' words.** Every message a player types goes into the trace, and with LangSmith, onto a website. Before you trace real players, check that your privacy promises allow it. `LANGSMITH_HIDE_INPUTS=true` and `LANGSMITH_HIDE_OUTPUTS=true` send the tree and the times without the words. The same goes for your own `traces.jsonl`: it's in `.gitignore`, so it isn't committed by mistake.

LangSmith isn't the only choice. **Langfuse** is an open-source tool for tracing and evals that you can run on your own server with Docker, or use as a hosted service. It plugs in the way `Tracer` does, as a callback handler in the config's `callbacks`. Have a look at [langfuse.com](https://langfuse.com) if you're curious. You won't need it for the course.

## A note on OpenTelemetry

Big companies often have one place where every service sends its traces, whatever language it's written in. The common standard for that is **OpenTelemetry**, and tools like Jaeger, Grafana and Datadog read it. Its words are the ones you learned today: a trace is a tree of spans.

LangSmith's library can send the same traces as OpenTelemetry instead, with `LANGSMITH_TRACING_MODE=otel` and the OpenTelemetry packages installed. You won't need this in the course. It's worth knowing it exists for the day someone asks, "can the AI's traces go where everything else's go?" The answer is yes.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A trace is a tree of spans: the run at the top, then its nodes, then their model and tool calls, each with its time, inputs, outputs and errors.
2. A callback handler, passed in the config's `callbacks`, hears every step of a run without changing a node. Its methods, like `on_chat_model_start`, `on_llm_end` and `on_tool_start`, are called as each step starts and ends.
3. `run_name`, `tags` and `metadata` in the config label a run, so you can find it later.
4. Saved traces, as JSON Lines, can be read back to find the slow and failing steps. Each retry is a span of its own.
5. LangSmith does the same on a website, switched on with `LANGSMITH_TRACING=true`. Traces hold players' words, so think about privacy before you send them anywhere.

**Tomorrow:** turn traces into a dataset of test cases, and write evaluators that score every answer.
