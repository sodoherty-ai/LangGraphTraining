# Week 3: Branching and loops

Every graph so far has been a straight line. This week your graphs start making decisions: which node to run next, whether to go round again, and when to give up. These are the moves that turn a pipeline into an agent. In week 5, the agent loop you build is exactly this week's loop, with an LLM making the decisions.

Still no AI this week. The decisions are plain Python, so you can see exactly why the graph went the way it did.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Conditional edges](day1_conditional_edges/README.md) | Route support tickets, then hand out quiz rewards with a path map | 45 min |
| 2 | [Loops](day2_loops/README.md) | Count down a rocket launch, then stop a ball that bounces too long | 45 min |
| 3 | [Command](day3_command/README.md) | Guard a castle gate, then run a traffic light | 40 min |
| 4 | [Choosing and debugging](day4_choosing_and_debugging/README.md) | Fix a buggy library, then build a riddle door from scratch | 50 min |
| 5 | [Capstone: explore the map](day5_capstone/README.md) | Walk Lanternfell's map, with a locked door, a trap and a maze | 2 hours |

## By the end of the week you'll be able to

- write routers, and attach them with conditional edges and path maps
- build loops, and stop runaway ones with the recursion limit
- use `Command` to update the state and choose the next node in one return
- choose between a normal edge, a router and a `Command`
- find out which way a graph went, by drawing and streaming it

## Before you start

You should have finished [week 2](../week02_state_in_depth/README.md), including the capstone, because this week's capstone reuses it.

Check everything works from the top of the repo:

```bash
uv run pytest week03_branching_and_loops --solutions
```

The last line of the output should say `85 passed`. Then start with [day 1](day1_conditional_edges/README.md).

Each day's folder has the same layout as before: a `README.md` lesson, `demos/`, `exercises/`, `tests/`, `solutions/` and a `quiz.html`. Open a terminal in the day's folder and work from there.
