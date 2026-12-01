# Week 13: Parallelism and map-reduce

So far, Grafholt has done one thing at a time. This week it does many things at once. You'll run nodes side by side, send as many branches as the data needs with `Send`, make a node wait for every branch, limit how many run together, and read inputs far too big for one prompt by cutting them into pieces.

By the end of the week, Grafholt has a **nightly report**. Every session played yesterday is reviewed at the same time, and the studio gets one page: where players got stuck, the bugs they hit, and the rule questions the rules expert couldn't answer.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Parallel branches](day1_parallel_branches/README.md) | Send out the morning watch, then stop the counting house losing gold | 40 min |
| 2 | [Send](day2_send/README.md) | Light every street, then read the town's petitions with a model | 45 min |
| 3 | [Waiting for every branch, and limits](day3_waiting_and_limits/README.md) | Start the wedding feast once, then share the scriptorium's desks | 40 min |
| 4 | [Map-reduce over big inputs](day4_big_inputs/README.md) | Read the guard book in batches, then shorten a long letter | 50 min |
| 5 | [Capstone: the nightly report](day5_capstone/README.md) | Review every game played yesterday, at once | 45 min |

## By the end of the week you'll be able to

- fan out to several nodes at once, and fan in again
- choose reducers that are safe when many branches write at the same time
- send one branch for each thing in a list with `Send`, and handle an empty list
- make a node wait for every branch with `defer=True`, or for a listed few with a join
- limit how many branches run at once with `max_concurrency`
- cut a big input into pieces, read them in parallel, and put the results back in order

## Before you start

You should have finished [week 12](../week12_multi_agent/README.md). The capstone uses week 10's rules expert, but only one of its words: the capstone reads what the expert said, and doesn't run it. You'll also use week 4's structured output, week 2's reducers and week 3's routers.

### Which model this week

Keep the model you used in week 12. If you use Ollama, that's `qwen3:8b`, the model this week was tested with. Days 1 and 3's demos need no model at all, and the tests use fakes, as always. Several model calls now run at once, so the timer may show one wait for all of them. A local model often answers them a few at a time, so they don't always finish faster. Day 3 explains why, and what to do about it.

There's nothing new to install. From the top of the repo, check everything works:

```bash
uv run pytest week13_parallelism --solutions
```

The last line of the output should say `43 passed`. Then start with [day 1](day1_parallel_branches/README.md).
