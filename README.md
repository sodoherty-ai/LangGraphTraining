# LangGraph: Newbie to Expert

A weekly course that takes you from your first LangGraph graph to building and shipping production agents. One concept a week. Every week adds a piece to **Helpdesk**, a support agent for a made-up shop, which ends up as a deployed multi-agent system.

The full outline is in [COURSE_PLAN.md](COURSE_PLAN.md).

## Getting started

You need [uv](https://docs.astral.sh/uv/) and Python 3.14 (uv will fetch it if you don't have it).

```bash
git clone <this repo>
cd LangGraphTraining
uv sync
uv run pytest week01_graphs_without_llm --solutions   # should be all green
```

Then open [week01_graphs_without_llm/README.md](week01_graphs_without_llm/README.md) and start.

## How each week works

```
weekNN_topic/
  README.md       the lesson
  demos/          runnable code from the lesson
  exercises/      short drills, stubbed with TODOs
  tests/          pytest checks for the exercises and the capstone
  solutions/      reference answers, including the capstone
  capstone.md     this week's Helpdesk step
helpdesk/         your capstone project, which grows every week
```

```bash
uv run pytest weekNN_topic              # check your work
uv run pytest weekNN_topic -k ex02      # one exercise
uv run pytest weekNN_topic -k capstone  # the capstone
uv run pytest weekNN_topic --solutions  # run the same tests against the reference answers
```

## Weeks

| Week | Topic | Status |
|---|---|---|
| 1 | [Graphs without an LLM](week01_graphs_without_llm/README.md) | Ready |
| 2 to 16 | See [COURSE_PLAN.md](COURSE_PLAN.md) | Coming |
