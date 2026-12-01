# Day 1: From graph to server

**Today:** put a graph on a server, and call it from another program. Describe your graphs in `langgraph.json`, start the LangGraph development server, and use the SDK's client to run a graph on it.
**Time:** about 40 minutes.

**Before you start:** open a terminal at the top of the repo, and go to this day's folder. Every command on this page runs from this folder. Today you'll use more than one terminal at a time. Each new terminal needs to be in this folder too, so whenever a step opens one, it shows this same `cd` again:

```bash
cd week16_deployment/day1_graph_to_server
```

You'll need week 6's threads and checkpointers, and a model in `.env`. The tests use fakes, so they need neither a model nor a server.

## Why a server?

Until now, Grafholt has run inside your own program: one player, at one terminal, and when the program stops, so does the game. A real game needs more. Many players at once, each with their own saves. Work that runs in the background, or every morning at six. And a way for anything to play, whether a web page, a phone app or a chat bot.

A **server** is a program that keeps running and waits for requests from other programs, its **clients**, over HTTP, the language of the web. The **LangGraph server** is a server made for graphs. You give it your graphs, and it gives every client an API to run them, with threads and saves built in. This week, Grafholt moves onto it.

## The development server

`langgraph dev` starts the LangGraph server on your own computer, for development. It needs no account and no database: it keeps everything in memory, and saves it to a `.langgraph_api/` folder when it stops, so your threads are still there next time. It also restarts by itself when you save a change to a graph.

It comes in the `langgraph-cli` package, which the course added for you, so `uv run langgraph` works already. Check it:

```bash
uv run langgraph --help
```

## langgraph.json

The server reads a file called **`langgraph.json`**, which says what to serve. Here's the one for today's demo, in `demos/langgraph.json`:

```json
{
  "dependencies": ["."],
  "graphs": {
    "town_crier": "./town_crier.py:make_graph"
  },
  "env": "../../../.env"
}
```

- **`graphs`** names each graph, and says where to find it: a file, a colon, and the name in that file. That can be a compiled graph, or a function that returns one, like `make_graph` here. The name, `town_crier`, is how clients ask for it.
- **`dependencies`** is where your code lives, so the server can import it. `.` means this folder.
- **`env`** is a file of settings for the server to load, like your `.env`. Paths are from the folder that holds `langgraph.json`, so `../../../.env` is the one at the top of the repo, three folders up.

---

## Learn: the town crier

**Open `demos/town_crier.py` in your editor.** The town crier turns news into an announcement. It's a small graph like any other, with two differences for the server:

1. **No checkpointer.** The server brings its own, and saves every thread's state for you. Don't compile the graph with one.
2. **The graph gets its own model.** Clients send runs to the server as JSON, and a model can't be sent as JSON. So `make_graph()` builds the graph with `get_model()`, and `langgraph.json` names `make_graph`. `build_graph(model)` still takes a model, so a test can pass in a fake one.

Start the server. It runs until you stop it, so it needs a terminal of its own. `langgraph dev` reads the `langgraph.json` in the folder it runs in, so `--directory demos` tells `uv` to run it in `demos/`, where today's is. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day1_graph_to_server
uv run --directory demos langgraph dev --no-browser
```

```
        Welcome to

╦  ┌─┐┌┐┌┌─┐╔═╗┬─┐┌─┐┌─┐┬ ┬
║  ├─┤││││ ┬║ ╦├┬┘├─┤├─┘├─┤
╩═╝┴ ┴┘└┘└─┘╚═╝┴└─┴ ┴┴  ┴ ┴

- 🚀 API: http://127.0.0.1:2024
- 🎨 Studio UI: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
- 📚 API Docs: http://127.0.0.1:2024/docs

This in-memory server is designed for development and testing.
For production use, please use LangSmith Deployment.
```

Then a few lines of log follow, as it starts up.

The server is up, at `http://127.0.0.1:2024`. `127.0.0.1` is your own computer, and `2024` is the **port**, the door on your computer that the server listens at. `--no-browser` stops it opening Studio, a website you'll meet at the end of today.

Open **http://127.0.0.1:2024/docs** in your web browser. That's the server's API: every request it understands, for assistants, threads, runs and more. You won't call these by hand, but it's good to know they're there. Any program, in any language, could use them.

Now, **open `demos/ask_the_crier.py`**. Leave the server running, and run it. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day1_graph_to_server
uv run demos/ask_the_crier.py
```

```
Assistant town_crier, for the graph town_crier
New thread: 01a232db-30b7-727f-8e8f-c63063c65148

News: The bridge reopens on Monday.
The crier is thinking...
Hear ye! The bridge reopens on Monday! Let the villagers rejoice and prepare for travel and trade once more!

News: A pie contest at the harvest fair.
The crier is thinking...
Hear ye! The harvest fair shall feature a pie contest, where bakers and home cooks alike may vie for the title of best pie in Grafholt! Come one, come all to taste, judge, and enjoy the sweet rewards of the season!

Announcements on this thread: 2
```

That was `qwen3:8b`. Your announcements and thread id will differ. Look at the first terminal too: the server logs each run, and the model's waiting timer ticks there now, because the model runs on the server. The numbered comments match these points:

3. **`get_sync_client(url=...)`** makes a client for the server. It knows the server's API, so you call methods instead of writing web requests. There's an async client too, `get_client()`, for async code like week 9's.
4. **Assistants.** The server makes an **assistant** for each graph in `langgraph.json`, with the same name. Tomorrow you'll make more of them.
5. **Threads.** `client.threads.create()` makes a thread on the server, and returns it as a dict. Its `thread_id` works like the `thread_id` you've used since week 6, but the server makes it, and keeps its saves.
6. **Runs.** A **run** is one run of a graph, on the server. `client.runs.wait(thread_id, 'town_crier', input=...)` starts one, waits for it to finish, and returns the final state, as a dict.
7. **The state stays on the server.** `client.threads.get_state(thread_id)` reads it back, with the graph's state in `'values'`. Here, both announcements are still there, because the server saved the thread after each run.

Stop the server with **Ctrl+C** in its terminal when you're done.

### Everything is JSON

Everything that goes to the server, and everything that comes back, travels as JSON. So the input is a dict, the result is a dict, and state that holds messages comes back as dicts, not as message objects. Keep server graphs' state to plain values where you can, and remember: a client never gets Python objects back, only their JSON.

## Do: exercise 1, serve the baker

**Open `exercises/ex1_the_baker.py`.** The baker of Grafholt prices each order. Her graph is done. Write `make_graph()`, then name it in `exercises/langgraph.json`, with the `.env` file too. The docstring says how.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then start the server, and leave it running. Stop the demo's server first, with **Ctrl+C**, if it's still going. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day1_graph_to_server
uv run --directory exercises langgraph dev --no-browser
```

## Do: exercise 2, order from the baker

**Open `exercises/ex2_the_order.py`.** Now the client side. Write `open_tab()`, which makes a thread for a customer, `place_order()`, which runs the baker on it, and `orders_so_far()`, which reads back the thread's state.

```bash
uv run pytest -k ex2
```

The tests use a fake server, so they don't need yours. With your server from exercise 1 still running, run it. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day1_graph_to_server
uv run exercises/ex2_the_order.py
```

```
You: Two loaves, please.
The baker is thinking...
Baker: Ah, two loaves for you, dear customer. That will be four copper pieces in total.

You: And a honey cake for my sister.
The baker is thinking...
Baker: A honey cake for your sister, what a sweet gesture! That will cost you 3 copper.

On your tab: ['Two loaves, please.', 'And a honey cake for my sister.']
```

That was `qwen3:8b`. Run it again, and it opens a new tab, so the list starts afresh. Then stop the server with **Ctrl+C**.

---

## Where it runs

`langgraph dev` is for development, on your computer. The same `langgraph.json`, and the same client code, work with the LangGraph server wherever it runs:

| Where | What | Needs |
|---|---|---|
| Your computer, for development | `langgraph dev`, today | nothing more |
| Your own server, in Docker | `langgraph up`, with Postgres. Not used in this course | a LangSmith API key or a licence key |
| LangChain's cloud | LangSmith Deployment | a LangSmith account |

On day 4 you'll also build a small server of your own, from open-source parts, to see what's under the hood.

## Studio, if you want it

**LangGraph Studio** is a website that connects to your running server. It draws your graphs, lets you run them and step through each node, and shows every thread's state. It's on LangSmith's website, so it needs a LangSmith account, which you may have made in week 15. With your server running, open the Studio link from the server's welcome message, or start the server without `--no-browser`, and it opens for you. You don't need it for the course.

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A server keeps running and waits for requests from clients. The LangGraph server runs your graphs for many clients at once, with threads and saves built in.
2. `langgraph.json` says what to serve: `graphs` by name, `dependencies` and `env`. `langgraph dev` serves them on your computer, with no account.
3. Server graphs have no checkpointer of their own, and get their model themselves, from a function like `make_graph()`.
4. The SDK's client calls the server: `get_sync_client(url=...)`, then `threads.create()`, `runs.wait()` and `threads.get_state()`.
5. Everything sent to and from the server is JSON, so state comes back as dicts.

**Tomorrow:** assistants, a thread for every player, and streaming a run as it happens.
