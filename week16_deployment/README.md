# Week 16: Deployment

Grafholt has grown up over fifteen weeks: agents, memory, retrieval, a team of agents, battles, retries and evals. But it still runs in one terminal, for one player. This week it goes live. You put your graphs on the **LangGraph server**, which runs them for many players at once, keeps every save, works in the background and on a schedule, and gives any program an API to play with. Then you give each player a key, and build a server of your own, in a container, with a real database.

By the end of the week, **Grafholt is live**: players with keys and saves of their own, a daily quest, and the nightly report, all on the server.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [From graph to server](day1_graph_to_server/README.md) | Serve the baker, then order from her over the API | 40 min |
| 2 | [Assistants, threads and streaming](day2_assistants_threads_streaming/README.md) | Keep the inn's guest book, then give the bard two voices | 40 min |
| 3 | [Background runs, crons and interrupts](day3_background_crons_interrupts/README.md) | Bake at dawn on a schedule, then answer the ferryman | 40 min |
| 4 | [Player keys, and your own server](day4_keys_and_your_own_server/README.md) | Guard the satchels with keys, then run the treasury in containers | 50 min |
| 5 | [Capstone: Grafholt goes live](day5_capstone/README.md) | Serve the game, a daily quest and the nightly report, and play it online | 50 min |

## By the end of the week you'll be able to

- serve graphs with `langgraph.json` and `langgraph dev`, and run them with the SDK's client
- make assistants with their own settings, and a thread for every player
- stream runs, and choose what happens when a player doesn't wait
- start background runs, schedule crons, and answer interrupts over the API
- give each player a key, and keep them to their own saves
- pack a server in a container, with Postgres, using Docker, Podman or another container tool

## Before you start

You should have finished [week 15](../week15_evals/README.md). This week leans on week 6's threads and checkpointers, week 7's interrupts, week 8's store, week 9's FastAPI server, and week 13's nightly report.

### No account needed

Everything this week runs on your own computer. `langgraph dev` runs the LangGraph server for development, with no account. Each day says where the same code goes next: the official server in containers, or LangChain's cloud, which need a LangSmith key.

### What's new to install

The course added `langgraph-cli`, which runs the server, and `langgraph-checkpoint-postgres`, which saves to Postgres. `uv run` installs them the first time. Day 4's second half also needs a container tool, like Podman or Docker Desktop. Day 4 helps you choose, and you can do days 1 to 3 without it.

### Which model this week

Keep the model you used in week 15. If you use Ollama, that's `qwen3:8b`, the model this week was tested with. Days 3 and 4's exercises need no model at all, and the tests use fakes, as always: a fake model, and a fake server.

From the top of the repo, check everything works:

```bash
uv run pytest week16_deployment --solutions
```

The last line of the output should say `47 passed`. Then start with [day 1](day1_graph_to_server/README.md).
