# Week 14: Reliability and the Functional API

Real games run on real servers, and things go wrong. Model providers have bad minutes, calls hang, servers crash. This week Grafholt learns to carry on through all of it: retrying errors that pass, falling back to a backup model, remembering answers it has already worked out, giving up on calls that take too long, and picking up after a crash from its last save, without handing anything out twice. Then a second way to write durable workflows: the Functional API, with plain Python functions.

By the end of the week, Grafholt has its first **battle**, and it **survives anything**: the provider going down mid-fight, and the server crashing twice.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Retries and fallbacks](day1_retries_and_fallbacks/README.md) | Get the ferry across, then find a backup town crier | 40 min |
| 2 | [Caching and timeouts](day2_caching_and_timeouts/README.md) | Spare the herbalist's time, then give up on a slow oracle | 40 min |
| 3 | [Durable execution, and side effects that happen once](day3_durable_execution/README.md) | Carry a caravan on after a breakdown, then pay every guard once | 45 min |
| 4 | [The Functional API](day4_functional_api/README.md) | Forge an order all at once, then a treasure hunt that survives a broken shovel | 40 min |
| 5 | [Capstone: survive anything](day5_capstone/README.md) | Fight the Crypt Warden while everything goes wrong | 50 min |

## By the end of the week you'll be able to

- choose which errors to retry, and how long to wait between tries
- fall back to a backup model, then to a plain answer from code, with an error handler
- cache a node's answers, with a key that holds exactly what the answer depends on
- stop async nodes that take too long, with a timeout
- carry a run on from its last save after a crash, and choose when saves are written
- make side effects happen once, with their own node and an idempotency key
- write a durable workflow with `@entrypoint` and `@task`, and choose between the two APIs

## Before you start

You should have finished [week 13](../week13_parallelism/README.md). This week leans on week 4's `RetryPolicy`, week 6's checkpointers and threads, and week 9's async nodes. The capstone uses week 10's rulebook.

### Which model this week

Keep the model you used in week 13. If you use Ollama, that's `qwen3:8b`, the model this week was tested with. Days 3 and 4 need no model at all, and the tests use fakes, as always.

Day 1 adds one new, optional setting to `.env`: `LLM_BACKUP_MODEL`, a backup model for when the main one fails. Leave it empty to use your main model as its own backup. To try a different one, set it to a model you have, like `llama3.2` with Ollama. Copy the new lines from `.env.example` into your `.env` if you like. `grafholt/llm.py` has a new function, `get_backup_model()`, that reads it.

There's nothing new to install. From the top of the repo, check everything works:

```bash
uv run pytest week14_reliability --solutions
```

The last line of the output should say `44 passed`. Then start with [day 1](day1_retries_and_fallbacks/README.md).
