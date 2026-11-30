# Week 1: Graphs without an LLM

This week there's no AI at all. That's on purpose.

LangGraph is a tool for building programs as **graphs**: boxes that do work, joined by arrows that say what happens next. Later in the course, some of those boxes will call an AI model. But if you learn LangGraph with an AI in the loop from day one, every bug looks like "the AI did something weird". So this week every box is a plain Python function whose output you can predict exactly. Once you understand the machine, adding the AI is easy.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Your first graph](day1_first_graph/README.md) | Fill in a node, then build a whole graph yourself | 40 min |
| 2 | [How state flows](day2_how_state_flows/README.md) | Predict a graph's output, then fix a bag that keeps losing things | 40 min |
| 3 | [Pipelines, and watching them run](day3_pipelines/README.md) | Build a three-step text pipeline, then a step-by-step debugger | 60 min |
| 4 | [When things go wrong](day4_when_things_go_wrong/README.md) | Fix a broken graph, draw graphs, and a challenge | 50 min |
| 5 | [Capstone: create your hero](day5_capstone/README.md) | Build the Lanternfell hero creator, then play it | 90 min |

## By the end of the week you'll be able to

- explain what LangGraph is for
- build a graph from state, nodes and edges, then run it
- predict exactly what a graph will return
- watch a graph run step by step, and draw a picture of it
- recognise the four most common beginner mistakes from their error messages

## Before you start

Make sure you've followed the setup in [START_HERE.md](../START_HERE.md), and that this works from the top of the repo:

```bash
uv run pytest week01_graphs_without_llm --solutions
```

The last line of the output should look like this:

```
============================== 61 passed in 0.40s ==============================
```

That runs every day's tests at once against the reference answers. Day to day, you'll run just that day's tests. If you see `61 passed`, start with [day 1](day1_first_graph/README.md).

## How the week is laid out

Each day has its own folder with everything you need for that day, and nothing else:

```
day1_first_graph/
  README.md      the lesson. Start here.
  demos/         code the lesson asks you to run
  exercises/     your exercises. You edit these.
  tests/         the tests that check your exercises
  solutions/     reference answers
  quiz.html      a short quiz to finish the day. Opens in your browser.
day2_how_state_flows/
  ...the same layout
```

Open a terminal in the day's folder and work from there. You never need to look in another day's folder.

Your capstone code goes in the `lanternfell/` folder at the top of the repo, because you'll keep adding to it every week.
