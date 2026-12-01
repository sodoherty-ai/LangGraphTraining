# Week 15: Observability and evaluation

Grafholt is a big app now, with agents, tools, a rules expert and battles. When a player says "the game master was slow", or "it said I had a sword I never bought", you need to see what happened, and prove it won't happen again. This week you learn both. First **observability**: tracing every step of a run, and reading traces back to find what was slow or failed. Then **evaluation**: datasets of test cases, evaluators written in code, models as judges, checks on the path an agent took, comparing prompts and models, and evals that run in CI.

By the end of the week, Grafholt has an eval suite that **proves it plays fair**, and catches a game master that doesn't.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Tracing](day1_tracing/README.md) | Tally what the innkeeper costs, then write the night watch's morning report | 40 min |
| 2 | [Datasets and evaluators](day2_datasets_and_evaluators/README.md) | Turn the librarian's visits into a dataset, then score her answers | 40 min |
| 3 | [Judges and trajectories](day3_judges_and_trajectories/README.md) | Check a kind judge before trusting it, then catch a postmaster who sends unasked | 45 min |
| 4 | [Comparing, and evals in CI](day4_comparing_and_ci/README.md) | Hold a bake-off between prompts and models, then guard the herald with a gate | 40 min |
| 5 | [Capstone: prove it plays fair](day5_capstone/README.md) | Test the game master and the rules expert, and catch a broken prompt | 50 min |

## By the end of the week you'll be able to

- trace every node, model call and tool call in a run, with a callback handler
- label runs with `run_name`, `tags` and `metadata`, and read saved traces back
- build a dataset of test cases from real traces
- write code evaluators, and run a dataset through your app to get pass rates
- use a model as a judge, and check it against your own labels first
- check an agent's trajectory: the tools it called, in order
- compare prompts and models fairly, and set bars that stop a bad change in CI
- send traces and evals to LangSmith, if you choose to

## Before you start

You should have finished [week 14](../week14_reliability/README.md). This week leans on week 5's agents and tools, week 10's rules expert, and last week's retries and error handlers.

### No account needed

Everything this week runs on your own computer. Two new modules in `grafholt/` are done for you: `tracing.py`, which records runs, and `evals.py`, which runs datasets and scores answers. **LangSmith**, LangChain's tracing and evaluation website, does the same jobs with an account, and each day has a short, optional section on it. Day 1 shows how to switch it on, if you'd like to.

### Which model this week

Keep the model you used in week 14. If you use Ollama, that's `qwen3:8b`, the model this week was tested with. Some exercises need no model at all, and the tests use fakes, as always. Days 3 to 5 use a model as a judge: `LLM_BACKUP_MODEL` from week 14 can be a different model to judge with.

There's nothing new to install. From the top of the repo, check everything works:

```bash
uv run pytest week15_evals --solutions
```

The last line of the output should say `60 passed, 1 skipped`. The skipped one is an eval, which you'll meet on day 4. Then start with [day 1](day1_tracing/README.md).
