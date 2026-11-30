# Day 4: Serving a graph on the web

**Today:** a small web server that streams a graph's words to a browser, and a graph that stops to ask the player a question, over the web.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week09_streaming_and_async/day4_serving_over_the_web
```

You'll need your `.env` for the demos, and week 7's interrupts for the second half. Today uses two new packages, already listed in the course's `pyproject.toml`: **FastAPI**, which turns Python functions into web addresses, and **uvicorn**, which runs them as a server. The first `uv run` today downloads them, so it takes a little longer.

No web experience is needed. Each demo has its web page written for you, inside the Python file, and this page explains the few lines of it that matter.

## How a page gets a stream

A browser normally asks for a page and gets it back all at once. For a story that types itself out, the server has to keep the answer open and send a bit more whenever it has some. The simplest way to do that is called **server-sent events** (SSE). The answer is plain text, sent a block at a time, and each block is one **event**:

```
event: words
data: "The lanterns"

event: done
data: ""
```

`event` is a name you choose, and `data` is what it carries. A blank line ends each event. On the page, a few lines of JavaScript called **`EventSource`** open the stream, and run some code for each event as it arrives.

| Word | What it means |
|---|---|
| route | a web address, like `/sing`, and the Python function that answers it |
| `EventSourceResponse` | FastAPI's way of saying "this route answers with a stream of events" |
| `ServerSentEvent` | one event: `ServerSentEvent(event='words', data='The lanterns')` |
| `EventSource` | the browser's side: it opens the stream and listens for each event |

---

## Learn: the bard, on the web

**Open `demos/the_bard_server.py` in your editor.** The bard sings about any topic, and the words appear in your browser as they're written. Run it:

```bash
uv run demos/the_bard_server.py
```

```
The bard is ready. Open http://127.0.0.1:8000 in your web browser.
Press Ctrl+C to stop the server.

INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

The server keeps running, and waits for visitors. Open **http://127.0.0.1:8000** in your web browser, press **Sing!**, and watch the verse appear. Each visit adds an `INFO` line in the terminal. When you're done, press **Ctrl+C** in the terminal to stop the server.

The numbered comments match these points:

1. **`create_app()`** builds a `FastAPI` app, and adds two routes to it with `@app.get(address)`. `/` sends back the web page. `/sing` sends back the song.
2. **`response_class=EventSourceResponse`** makes `/sing` a stream. Its function is an async generator, like yesterday's wishing well. `topic: str` is read from the address, so `/sing?topic=owls` calls it with `topic='owls'`.
3. **`yield ServerSentEvent(event='words', data=chunk.text)`** sends one event to the browser, the moment it's yielded. The song's words come from `astream()` with `'messages'`, as on days 2 and 3. FastAPI turns `data` into JSON, so a piece of text with a line break in it can't break the stream.
4. **`new EventSource('/sing?topic=...')`** in the page opens the stream. `addEventListener('words', ...)` runs for every `words` event, and `JSON.parse(event.data)` turns the data back into text.
5. **The `done` event** tells the page the song is over, and it calls `source.close()`. Without it, the browser thinks the line dropped, and opens the stream again a few seconds later. So the bard would sing the song over and over.

The page is just one way to read the stream. With the server still running, open a **second** terminal and ask for the stream yourself, with `curl` (it comes with macOS, Linux and Windows 10 or later). `-N` tells it to show each piece as it arrives:

```bash
curl -N 'http://127.0.0.1:8000/sing?topic=owls'
```

```
event: words
data: "H"

event: words
data: "oo"

event: words
data: " h"

event: words
data: "oo"

event: words
data: ","

event: words
data: " the"

event: words
data: " owl"

event: words
data: " flies"

...

event: done
data: ""
```

The `...` stands for the rest of the verse: one event for each piece, 46 in all on this run. Joined up, it read "Hoo hoo, the owl flies in the night, / Silent wings through moonlit light...". Your verse will be different. That's exactly what the browser reads, one event at a time.

`main()` creates the model and the app once, and the server uses them for every visitor. Each request is its own run of the graph, so the bard can sing to several visitors at once. That's yesterday's async paying off: while one song waits on the model, the server gets on with the others.

## Do: exercise 1, the riddle stone

**Open `exercises/ex1_the_riddle_stone.py`.** The talking stone on the hill has a web page, but nothing to say yet. Write `riddle_events()`, which turns the graph's stream into events, and the `/riddle` route that sends them.

```bash
uv run pytest -k ex1
```

The tests don't start a real server. FastAPI's **`TestClient`** sends a request straight to your app and gives back everything it sent, so a test can read your events.

Then run the stone, and open http://127.0.0.1:8000:

```bash
uv run exercises/ex1_the_riddle_stone.py
```

## Learn: a question, over the web

In week 7, a graph stopped on `interrupt()`, the terminal asked the player, and `Command(resume=...)` carried on. On the web, there's no `input()` to wait on. The trick is to split it into **two requests**: the first runs until the interrupt, and sends the question. The player answers in the page, and the page asks a second route to resume.

**Open `demos/the_gate_server.py` in your editor.** The gatekeeper won't open until you say who you are. Run it, open http://127.0.0.1:8000, and press **Knock on the gate**:

```bash
uv run demos/the_gate_server.py
```

Then try both requests with `curl` in a second terminal. The first one stops at the question:

```bash
curl -N 'http://127.0.0.1:8000/knock?thread=test'
```

```
event: question
data: "Who goes there?"

event: done
data: ""
```

The second one answers it, on the same thread:

```bash
curl -N 'http://127.0.0.1:8000/answer?thread=test&reply=a%20weary%20baker'
```

```
event: words
data: "H"

event: words
data: "ollow"

event: words
data: "mere"

event: words
data: " does"

event: words
data: " not"

event: words
data: " welcome"

...

event: done
data: ""
```

Joined up, the gatekeeper said "Lanternfell does not welcome bakers—your bread does not feed the Hollow. Turn back, or taste ash." Yours will say something else.

(`%20` is how an address writes a space.) Here's how it works:

6. **When the graph stops on an interrupt**, the `'updates'` stream sends one last part, `{'__interrupt__': (Interrupt(value='Who goes there?'),)}`. `gate_events()` turns it into a `question` event. Everything else is the same two-mode stream as day 2's herald: words from the `decide` node, as they're written.
7. **Either way, the stream ends with `done`**: the graph finished, or it's waiting for an answer. The stream doesn't wait for the player. The checkpointer remembers where the graph stopped, as in week 7.
8. **`/answer` resumes the thread** with `Command(resume=reply)`, and streams the rest through the same `gate_events()`.
9. **A `question` event** in the page shows the question and a box to answer it.
10. **The answer goes to `/answer`**, with the same thread id as the knock. The page makes a new id for each visitor with `crypto.randomUUID()`, so two visitors never share a gate.

## Do: exercise 2, the toll bridge

**Open `exercises/ex2_the_toll_bridge.py`.** The troll asks for a toll before anyone crosses. Write `bridge_events()`, which sends the troll's question and words, and the `/answer` route that resumes the graph.

```bash
uv run pytest -k ex2
```

Then try to cross, at http://127.0.0.1:8000:

```bash
uv run exercises/ex2_the_toll_bridge.py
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

1. Server-sent events stream text to a browser: each event has a name and some data, and a blank line ends it.
2. A FastAPI route with `response_class=EventSourceResponse` is an async generator that yields `ServerSentEvent`s. Each one goes out the moment it's yielded.
3. In the page, `EventSource` listens for each event. Send a `done` event, and close the stream on it, or the browser opens it again.
4. An interrupt over the web is two requests: the first streams until the question, and the second resumes the same thread with `Command(resume=...)`.
5. `TestClient` tests a web app without starting a server.

**Tomorrow:** the capstone. Lanternfell goes on the web, with narration that types itself out, progress like "The game master is rolling dice...", and week 7's choices as buttons.
