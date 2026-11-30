# Week 4: Adding an LLM

For three weeks your graphs have made every decision with plain Python. This week a large language model joins them. You'll call Claude, OpenAI or a free local model through one helper, put model calls inside nodes, get replies back as Python objects you can trust, and test it all without spending a penny.

By the end of the week, Lanternfell understands whatever the player types, and a narrator tells the story. But the game's rules stay in your code, where the model can't bend them.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Talking to a model](day1_talking_to_a_model/README.md) | Set up a provider, then chat with a grumpy innkeeper | 50 min, plus setup |
| 2 | [An LLM inside a node](day2_llm_in_a_node/README.md) | Name a quest, then build an oracle chat graph | 50 min |
| 3 | [Structured output](day3_structured_output/README.md) | Take potion orders, then guard the town gate | 50 min |
| 4 | [Testing and failures](day4_testing_and_failures/README.md) | Write tests for a fortune teller, then cast spells that can fizzle | 55 min |
| 5 | [Capstone: the narrator](day5_capstone/README.md) | Lanternfell understands the player, and narrates the story | 1 hour |

## By the end of the week you'll be able to

- set up Claude, OpenAI or Ollama, and keep API keys out of git
- send messages to a model, and hold a conversation
- call a model inside a node, passing the model in through the context
- get structured output with Pydantic, and route on a model's decision
- test LLM code with fake models, retry failed calls, and fall back on bad replies

## Before you start

You should have finished [week 3](../week03_branching_and_loops/README.md), including the capstone, because this week's capstone builds on it.

This week adds new packages. From the top of the repo, install them:

```bash
uv sync
```

Then check everything works:

```bash
uv run pytest week04_adding_an_llm --solutions
```

The last line of the output should say `65 passed`. The tests use fake models, so they don't need a key. Then start with [day 1](day1_talking_to_a_model/README.md), which sets up a real one.
