# Day 4: Player keys, and your own server

**Today:** two steps toward a server real players can use. First, keys: the server checks who is asking, and each player only ever sees their own saves. Then a server of your own, in a container, that keeps its saves in a real database, Postgres, so they outlast any restart.
**Time:** about 50 minutes.

**Before you start:** open a terminal at the top of the repo, and go to this day's folder. Every command on this page runs from this folder. Today you'll use more than one terminal at a time. Each new terminal needs to be in this folder too, so whenever a step opens one, it shows this same `cd` again:

```bash
cd week16_deployment/day4_keys_and_your_own_server
```

You'll need days 1 to 3, week 6's checkpointers, and week 9's FastAPI web server. Nothing today needs a model. The second half needs a container tool, which the README helps you install. The tests need neither.

## Who's asking?

Until now, anyone who could reach the server could read every thread. Fine on your own computer. On the internet, Ada could read Brin's saves, and anyone could play as anyone. A server needs two checks:

- **Authentication**: who is this? Each request carries a key, and the server looks it up. No key, or a wrong one, and the request is turned away.
- **Authorization**: what may they do? Once the server knows it's Ada, it only lets her near Ada's threads.

The LangGraph server does both with an `Auth` object from `langgraph_sdk`, named in `langgraph.json`:

```json
"auth": {
  "path": "./players.py:auth"
}
```

The keys themselves are secrets, so they never go in your code or your repo. They go in `.env`, which git ignores. **Open `.env.example`** at the top of the repo, copy its `PLAYER_KEYS` line to the end of your `.env`, and make up your own keys if you like:

```
PLAYER_KEYS=ada:open-sesame,brin:hazelnut-tea
```

A real game wouldn't keep a list like this. Players would sign in through a login service, which hands their app a token, and `@auth.authenticate` would check the token with that service. The shape of the code stays the same.

---

## Learn: the two players

**Open `demos/players.py` in your editor.** It's the server's auth. Then **open `demos/the_two_players.py`**, where Ada and Brin each use the server with their own key. Start the server, in a terminal of its own. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
uv run --directory demos langgraph dev --no-browser
```

Then leave the server running, and run the players. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
uv run demos/the_two_players.py
```

```
Ada wrote in her diary. Its owner: ada
Threads Ada can find: 1
Threads Brin can find: 0
Brin tries to read Ada's diary: not found
A stranger with a made-up key: turned away
```

Run it again, and Ada can find two threads: the server kept the first. Brin still finds none. In the server's terminal, Brin's try shows as a 404, "not found", and the stranger's as a 401. The numbered comments match these points:

1. **`auth = Auth()`** is the server's auth. Its decorators add the checks.
2. **`@auth.authenticate`** runs on every request. It gets the request's headers, as bytes, and returns who's asking. To refuse, it raises `Auth.exceptions.HTTPException` with status `401`, the web's code for "who are you?".
3. **`@auth.on.threads`** runs on every request about threads: making, reading, searching, running. `ctx.user.identity` is who `authenticate` said it was. The handler labels a new thread's metadata with its owner, and returns a **filter**, `{'owner': 'ada'}`: the server only lets Ada near threads whose metadata matches it. `@auth.on.assistants`, `@auth.on.crons` and `@auth.on.store` do the same for the other parts of the server.
4. **Plain `@auth.on`** handles every part that has no handler of its own: here, assistants, crons and the store. Returning `True` lets any player use them. Without it, the server warns at startup that those parts have no checks, because a forgotten handler is a common way for one player to see another's data. Always say what happens to every part, even when the answer is "anyone may".
5. **The client sends the key** in a header, with every request: `get_sync_client(url=..., headers={'x-player-key': key})`.
6. **Brin can't find Ada's thread**, even with its id. To him, it doesn't exist, so he gets `NotFoundError`.
7. **A wrong key is turned away** with `AuthenticationError`, before it reaches any thread.

Stop the server with **Ctrl+C** when you're done.

## Do: exercise 1, the gatekeeper

**Open `exercises/ex1_the_gatekeeper.py`.** Every player keeps a satchel on the server, and no one may peek in anyone else's. Write `who_is_it()` and `own_threads()`.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Stop the demo's server with **Ctrl+C**, if it's still going. Then start this one, in a terminal of its own. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
uv run --directory exercises langgraph dev --no-browser
```

**Open `exercises/try_the_gate.py`**, which is done for you. Leave the server running, and run it. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
uv run exercises/try_the_gate.py
```

```
Ada finds satchels belonging to: ['ada']
Brin finds satchels belonging to: ['brin']
Brin tries to open Ada's satchel: not found. The gate holds.
A stranger with a made-up key: turned away. The gate holds.
```

Stop the server with **Ctrl+C** when you're done.

---

## A server of your own

`langgraph dev` keeps everything in memory, in one program on your computer. For real players, the server must run somewhere else, all the time, and keep its saves in a database that survives a restart. You have three ways to get there:

| Way | What it is | Needs |
|---|---|---|
| LangSmith Deployment | LangChain runs the LangGraph server for you, in their cloud | a LangSmith account |
| `langgraph up` | the LangGraph server, with Postgres, in containers on your own machine | a LangSmith API key or a licence key |
| Your own | a small web server, which you write, with a Postgres checkpointer | nothing but open-source parts |

The first two give you everything from days 1 to 3: assistants, background runs, crons, auth. Your clients and `langgraph.json` work as they are. This course doesn't run either of them, because both need an account. If you try `langgraph up` later, three things trip people up:

- Run it in the folder that holds `langgraph.json`. Its `-c` option names a `langgraph.json`, not a `.env`: the `.env` is the one `langgraph.json` names.
- Put `LANGSMITH_API_KEY` in that `.env` first, or it stops before it starts.
- It runs the `docker` command itself, not `podman`, so it expects Docker, or a tool that gives you a `docker` command.

Today you build the third, to see what's under the hood: a graph, a checkpointer that saves to Postgres, and a web API in front, all in containers. It's how you'd put any graph online.

### Containers

A **container** is a program packed with everything it needs to run: its own copy of Python, its packages, its code. It runs the same on your laptop, a colleague's, or a server in a data centre, with nothing installed but a container tool. You describe how to pack it in a **Dockerfile**, and the tool builds an **image** from it. A running copy of an image is a container.

Most apps need more than one container, like a web server and its database. A **compose file**, `compose.yaml`, describes them all, and one command starts them together, on a private network where they can reach each other by name.

### Which container tool?

Any tool that runs Docker images will do. Pick one:

- **Docker Desktop**: the original, from Docker. Free for personal use and small companies.
- **Rancher Desktop**: free and open source, with the same `docker` command.
- **Podman** (and **Podman Desktop**): free and open source, from Red Hat. Its command is `podman`, and `podman compose` runs compose files. Install both from [podman.io](https://podman.io), open Podman Desktop, and follow its setup: it makes a Podman machine, the small Linux computer your containers run in. `podman compose` also needs a compose tool, which Podman Desktop offers to install under its settings, as Compose.
- **Lima**, or **Colima**, built on it: free and open source, for macOS and Linux, from the terminal.

This page uses `docker compose`. With Podman, type `podman compose` instead. Everything else is the same. On macOS and Windows, start your tool before you go on: Docker and Rancher Desktop are apps, and Podman needs `podman machine start`. Check it works:

```bash
docker compose version     # or: podman compose version
```

If compose ever stops with `docker-credential-osxkeychain: executable file not found`, a Docker app you used before left a setting behind. Open `~/.docker/config.json`, delete its `"credsStore": "osxkeychain"` line, and try again.

---

## Learn: the guest book

**Open `demos/guest_book.py` in your editor.** It's a FastAPI web server, like week 9's, that runs a graph and saves each guest's visits. Then look at the files that pack it:

- **`demos/requirements.txt`**: the packages it needs, each with an exact version, so the image is the same every time it's built.
- **`demos/Dockerfile`**: start from an image with Python in it, install the packages, copy in the code, and say how to start it. Each line is explained in its comment.
- **`demos/compose.yaml`**: two containers. `db` runs Postgres, from its official image. `app` is the guest book, built from the Dockerfile. Each line is explained in its comment.

The database needs a password, and it's a secret, so it goes in your `.env` at the top of the repo, with your other secrets. **Open `.env.example`** again, copy its `DB_PASSWORD` line to the end of your `.env`, and choose your own password.

Build the image, and start both containers. `--env-file ../../.env` tells compose where your `.env` is, two folders up, and `-f` which compose file to use. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
docker compose --env-file ../../.env -f demos/compose.yaml up --build
```

The first time takes a minute or so, while it downloads Python and Postgres, and installs the packages. Then it shows both containers' logs as they run:

```
db-1   | 2026-12-01 18:33:29.377 UTC [1] LOG:  database system is ready to accept connections
app-1  | INFO:     Application startup complete.
app-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

Open **http://127.0.0.1:8000/docs** in your web browser. FastAPI makes this page for every app: it lists the guest book's API, and each request has a **Try it out** button. Try `POST /guests/{name}/visit` a few times, with your name. Or ask with `curl`. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
curl -X POST http://127.0.0.1:8000/guests/Ada/visit
```

```
{"name":"Ada","visits":1}
```

Run it again, and it says `"visits":2`. Now the real test. Stop the containers with **Ctrl+C**, start them again with `docker compose --env-file ../../.env -f demos/compose.yaml up`, in the same terminal, and ask how often Ada has visited:

```bash
curl http://127.0.0.1:8000/guests/Ada
```

```
{"name":"Ada","visits":2}
```

Her visit survived. The saves are in Postgres, and Postgres keeps its files in a **volume**, which outlasts the containers. The numbered comments in `guest_book.py` match these points:

1. **`make_app()` gets the graph**, so a test can give it one with an `InMemorySaver`, and need no database.
2. **Each guest is a thread.** The thread id is the guest's name here. The LangGraph server makes ids for you, and keeps the names in metadata, as on day 2.
3. **Settings and secrets come from the environment.** `compose.yaml` sets `DATABASE_URL` for the container, with the password from `.env`. The image holds no secrets, so it can be shared, and the same image can run against any database.
4. **`PostgresSaver`** is week 6's checkpointer, saving to Postgres instead of SQLite. It's in the `langgraph-checkpoint-postgres` package, with `psycopg`, which talks to Postgres. `setup()` makes its tables the first time.
5. **`0.0.0.0`** makes the server listen on every network, so it can be reached from outside its container. With `127.0.0.1`, only the container itself could reach it.

### What about the model?

The guest book needs no model, on purpose. A graph that calls a model would run in the container, and Ollama would stay on your computer, where it can use your GPU: containers on a Mac or Windows can't. Inside a container, `127.0.0.1` is the container itself, so it can't find Ollama there. It reaches your computer at `host.docker.internal` with Docker, or `host.containers.internal` with Podman, so you'd set `OLLAMA_HOST=http://host.docker.internal:11434` in the container's environment. A model with an API key, like Claude or OpenAI, needs only its key, passed in from `.env` like the password.

When you're done, stop the containers with **Ctrl+C**, then remove them:

```bash
docker compose --env-file ../../.env -f demos/compose.yaml down        # removes the containers, and keeps the volume
docker compose --env-file ../../.env -f demos/compose.yaml down -v     # removes the volume too, and every save in it
```

## Do: exercise 2, the treasury

**Open `exercises/ex2_the_treasury.py`.** Grafholt's treasury keeps a purse of coins for every player. Write `make_app()`: a deposit, and a way to see a purse. The `Dockerfile` and `compose.yaml` in `exercises/` are done for you, and match the demo's.

```bash
uv run pytest -k ex2
```

The tests use FastAPI's test client, which calls your app without a server, and an `InMemorySaver`. Then start it in containers. Stop the demo's containers first, with **Ctrl+C** and `docker compose --env-file ../../.env -f demos/compose.yaml down`, if they're still running. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
docker compose --env-file ../../.env -f exercises/compose.yaml up --build
```

Make a deposit, and look in the purse. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day4_keys_and_your_own_server
curl -X POST http://127.0.0.1:8000/purses/ada/deposit -H 'Content-Type: application/json' -d '{"coins": 5}'
curl http://127.0.0.1:8000/purses/ada
```

```
{"player":"ada","coins":5}
{"player":"ada","coins":5}
```

On Windows, the deposit is easier from **http://127.0.0.1:8000/docs**. Stop and restart the containers, and the coins are still there. Then `docker compose --env-file ../../.env -f exercises/compose.yaml down` when you're done.

---

## Quiz: check what stuck

Eight quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. Authentication says who is asking, and authorization what they may do. `@auth.authenticate` checks each request's key, and `@auth.on.threads` returns a filter, so each player only finds their own threads.
2. Keys and passwords are secrets: they live in `.env`, never in your code, your repo or your images.
3. A container packs a program with everything it needs. A Dockerfile builds its image, and a compose file runs several containers together.
4. Any Docker-compatible tool will do: Docker Desktop, Rancher Desktop, Podman or Lima.
5. `PostgresSaver` keeps your graph's saves in Postgres, in a volume that outlasts the containers.

**Tomorrow:** the capstone. Grafholt goes live on the LangGraph server, with a key for every player, a save for each, a daily quest, and the nightly report.
