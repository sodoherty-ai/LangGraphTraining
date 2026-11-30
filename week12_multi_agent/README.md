# Week 12: Multi-agent systems

Since week 5, every agent in Grafholt has worked alone: one model, one prompt, one set of tools. This week you'll put several agents together. You'll learn when a team of agents is worth it and when one agent does better, then four ways to join agents up: a supervisor that chooses who acts next, handoffs from one agent to another, a swarm that keeps a conversation going, and teams of teams that share only what they need.

By the end of the week, the Lantern Inn by the North Gate has three regulars, each an agent with a goal of their own. A director chooses who answers what the player says, and the regulars hand the conversation to each other, in the middle of a game.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [One agent or a team](day1_one_agent_or_a_team/README.md) | Join the harbour master's team, then write the newsroom's editor | 45 min |
| 2 | [Handoffs](day2_handoffs/README.md) | Write the stables' handoff tool, then join up the apothecary | 45 min |
| 3 | [Swarm style](day3_swarm/README.md) | Keep the library's reader with the right desk, then run the watch house over many turns | 40 min |
| 4 | [Teams of teams](day4_teams_of_teams/README.md) | Brief the expedition's teams, then put two teams under the fair's organiser | 45 min |
| 5 | [Capstone: talk at the Lantern Inn](day5_capstone/README.md) | Bring the inn's regulars to life, with a director and handoffs | 45 min |

## By the end of the week you'll be able to

- decide whether a job needs a team of agents, or one agent
- write a supervisor that chooses who acts next, with structured output, a fallback and a cap on rounds
- write a handoff tool that passes the conversation to another agent with `Command.PARENT`
- add agents as nodes with `destinations=`, and cap handoffs so they can't loop
- keep a conversation going over many turns with an `active` key, a router and a checkpointer
- put teams under a supervisor, and choose what each agent sees: the whole conversation, a brief and a report, or a summary

## Before you start

You should have finished [week 11](../week11_subgraphs/README.md). The capstone adds a part to week 11's main graph, so that capstone needs to pass its tests. You'll also use week 5's `create_agent()` and tools that return a `Command`, and week 4's structured output.

### Which model this week

Keep the model you used in week 11. If you use Ollama, that's `qwen3:8b`, the model this week was tested with. Every demo and exercise this week can run with a model, since every agent needs one, but the tests use fake models, as always. A team makes more model calls than one agent, so the demos take a little longer than usual. The timer shows they're working.

There's nothing new to install. From the top of the repo, check everything works:

```bash
uv run pytest week12_multi_agent --solutions
```

The last line of the output should say `47 passed`. Then start with [day 1](day1_one_agent_or_a_team/README.md).
