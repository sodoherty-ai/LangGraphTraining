# Week 1: Graphs without an LLM

This week there's no AI at all. That's on purpose.

LangGraph is a tool for building programs as **graphs**: boxes that do work, joined by arrows that say what happens next. Later in the course, some of those boxes will call an AI model. But if you learn LangGraph with an AI in the loop from day one, every bug looks like "the AI did something weird". So this week every box is a plain Python function whose output you can predict exactly. Once you understand the machine, adding the AI is easy.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Your first graph](day1_first_graph.md) | Fill in a node, then build a whole graph yourself | 40 min |
| 2 | [How state flows](day2_how_state_flows.md) | Predict a graph's output, then fix a bag that keeps losing things | 40 min |
| 3 | [Pipelines, and watching them run](day3_pipelines.md) | Build a three-step text pipeline, then a step-by-step debugger | 60 min |
| 4 | [When things go wrong](day4_when_things_go_wrong.md) | Fix a broken graph, draw graphs, and a challenge | 50 min |
| 5 | [Capstone: create your hero](day5_capstone.md) | Build the Hollowmere hero creator, then play it | 90 min |

## By the end of the week you'll be able to

- explain what LangGraph is for
- build a graph from state, nodes and edges, then run it
- predict exactly what a graph will return
- watch a graph run step by step, and draw a picture of it
- recognise the four most common beginner mistakes from their error messages

## Before you start

Make sure you've followed the setup in [START_HERE.md](../START_HERE.md), and that this works:

```bash
uv run pytest week01_graphs_without_llm --solutions
```

It should end with a line like `61 passed`. If it does, start with [day 1](day1_first_graph.md).

## What's in this folder

```
README.md          this page
day1_...md         one lesson per day. Start here each day.
demos/             code the lessons ask you to run
exercises/         your exercises. You edit these.
tests/             the tests that check your exercises. Don't edit these.
solutions/         reference answers. Try not to peek too early.
```

Your capstone code goes in the `hollowmere/` folder at the top of the repo, not in this folder.
