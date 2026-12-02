# Expert challenges

You started sixteen weeks ago with a graph that rolled a hero's stats. Since then you've built a whole game on LangGraph: agents with tools, saves and undo, characters who remember you, a rules expert, a team of AI regulars at the inn, a nightly report, a game that survives crashes, evals that prove it plays fair, and servers that run it for every player.

Now you leave the game behind. These challenges work on real things: live Wikipedia articles, a shop running in containers on your machine, and insurance claims that arrive as PDFs. It's time to find out what you can do on your own.

There are no lessons here, and no step-by-step instructions. Each challenge gives you what you'd get on your first day on a real project: **a brief, a kit, some data, and acceptance tests**. How you design the graph is up to you. When the tests pass, you've built something you could show anyone.

## The three challenges

| Challenge | You build | It stretches |
|---|---|---|
| [A. Deep research agent](a_deep_research/README.md) | An agent that researches real questions in Wikipedia and writes a report where every claim cites its source | Planning with a person, `Send`, reflection loops, budgets, live sources, evals |
| [B. Incident response agent](b_incident_response/README.md) | An on-call engineer for a real shop running in containers on your machine: it investigates, asks before it touches anything, and drafts the postmortem | Hypothesis loops, safety, interrupts, durability, real systems |
| [C. Claims pipeline](c_claims_pipeline/README.md) | The engine behind an insurer's claims desk: a day's claim PDFs read with docling, checked, screened for fraud and decided | Map-reduce, self-correction, a fraud agent, human review, throughput |

**Pick two.** Expect about 8 to 12 hours each. If you love them, do all three.

These are the kinds of systems people build with LangGraph at work. A research agent, an incident responder and a document pipeline each look simple in a demo and get hard the moment they meet real use: budgets run out, models answer badly, machines restart, and some decisions must wait for a person. You've met every one of those problems in Grafholt. Now you solve them without the hand holding.

## How a challenge works

Each challenge's folder looks like this:

```
a_deep_research/
  README.md       the brief: the story, what to build, and what the tests check
  data/           the data it works on
  starter/        where you work: kit.py is done for you, the rest is yours
  tests/          the acceptance tests
  solutions/      a reference solution, for when you've finished
```

Open a terminal at the top of the repo, and go to the challenge's folder:

```bash
cd expert_challenges/a_deep_research
```

Every command in a challenge runs from there:

```bash
uv run pytest                  # the acceptance tests, against your starter/
uv run pytest --evals          # the tests, and the evals, with your real model
uv run starter/research.py     # run your agent
```

At the start, every test fails. That's the point: the tests are your to-do list. When they all pass, and your agent does well on the evals with a real model, you're done.

### The one rule

Your design is free, except in one place. The tests can't use a real model, so they stand in for it: they answer each request by the schema it asks for. So **ask the model only through the kit's schemas**, with `model.with_structured_output(...)`, and keep the names the brief lists. Everything else, the nodes, the state, the edges, how many graphs, is yours to decide.

### The reference solution

Each `solutions/` folder has one way to do it, and it passes every test. It's not the only way, or even the best one. Don't open it until your own version passes, then compare. You'll often find you did something better.

`uv run pytest --solutions` runs the tests against it, if you want to see what passing looks like.

## Before you start

You need all sixteen weeks. Each brief lists the weeks it leans on most, so you know where to look back. Use the model you used in week 16. If you use Ollama, that's `qwen3:8b`.

A few habits that help on any project this size:

1. **Draw the graph first**, on paper, before you write a line. Nodes, edges, and what's in the state at each step.
2. **Make one test pass at a time.** Run it with `-k`, like `uv run pytest -k plan`.
3. **Run your agent with a real model early.** The tests check the plumbing. A real model shows you whether it's any good.
4. **Commit when a test goes green**, so you can always get back to something that worked.

When you're stuck, the course is your reference: every idea you need is in one of its weeks.

Good luck, and enjoy them.
