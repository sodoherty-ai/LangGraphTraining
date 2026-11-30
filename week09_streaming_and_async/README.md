# Week 9: Streaming and async

So far, a graph thinks, and then answers. For a player, that's a long silence followed by a wall of text. This week the game comes alive: news from inside a step while it works, a model's reply typed out word by word, many players served at once with async, and finally a web page that streams the story as it's written.

By the end of the week, Lanternfell runs in your web browser, with narration that types itself out, progress like "The game master is rolling dice...", and week 7's questions as buttons.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Stream modes](day1_stream_modes/README.md) | Spread the town crier's news as it happens, then keep the mill's ledger from one run | 40 min |
| 2 | [Streaming a model's words](day2_streaming_tokens/README.md) | Hear a fortune word by word, then a herald's headline and proclamation | 40 min |
| 3 | [Async](day3_async/README.md) | Cook for every table at once, then listen to a wishing well | 45 min |
| 4 | [Serving a graph on the web](day4_serving_over_the_web/README.md) | Put the riddle stone on the web, then ask for a troll's toll in a browser | 50 min |
| 5 | [Capstone: live narration](day5_capstone/README.md) | Play Lanternfell in a web page, with the story typed out live | 1 hour |

## By the end of the week you'll be able to

- choose a stream mode, or several at once, and read each kind of part
- send progress from inside a node with `runtime.stream_writer()`
- stream a model's words from any node, and keep only the ones the player should see
- write async nodes, and run graphs with `ainvoke()`, `astream()` and `asyncio.gather()`
- serve a graph from FastAPI with server-sent events, and handle interrupts over the web

## Before you start

You should have finished [week 8](../week08_long_term_memory/README.md). This week's capstone builds on the week 8 game, which builds on weeks 5 to 7, so those capstones' tests should pass.

Day 1 doesn't use a chat model, so it runs instantly. The demos on days 2 to 4, and the capstone, use your model. The tests use fake models, as always.

This week adds two packages: FastAPI, which turns Python functions into web addresses, and uvicorn, which runs them as a web server. From the top of the repo, install them and check everything works:

```bash
uv sync
uv run pytest week09_streaming_and_async --solutions
```

The last line of the output should say `47 passed`. Then start with [day 1](day1_stream_modes/README.md).
