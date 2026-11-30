# Week 11: Subgraphs

Lanternfell has grown one file a week, and most of those files hold a graph: the map, the game master, the saved turn, the rules expert. This week you'll learn to put whole graphs inside other graphs, as parts. A part keeps its own state and its own tests, and a small graph on top joins the parts together.

By the end of the week, Lanternfell has a small main graph that sends each thing the player types to the right part: a move goes to the game's turn, and a question goes to week 10's rules expert, in the middle of a game.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [A graph as a node](day1_a_graph_as_a_node/README.md) | Put the forge inside the smithy, then keep the town crier's list from doubling | 40 min |
| 2 | [A subgraph with a state of its own](day2_different_state/README.md) | Send a letter through the scribe, then have the fortune teller read a card | 40 min |
| 3 | [Saves and questions inside subgraphs](day3_saves_and_questions/README.md) | Ask for the ferry fare, then teach a parrot to remember | 45 min |
| 4 | [Streaming from subgraphs, and a project made of parts](day4_streaming_and_structure/README.md) | Log the night watch's patrols, then pass on only the storyteller's words | 45 min |
| 5 | [Capstone: a game made of parts](day5_capstone/README.md) | Join the game's turn and the rules expert under one small graph | 45 min |

## By the end of the week you'll be able to

- add a compiled graph to another graph as a node, sharing state keys with it
- keep a subgraph's own keys inside it, and stop a shared list from doubling with an input schema
- call a subgraph with a different state from a node that translates in and out, with its own context
- give only the parent a checkpointer, and resume a question asked inside a subgraph
- let a subgraph remember between runs with `checkpointer=True`
- stream from inside subgraphs, and tell where each part came from by its namespace
- lay out a project as one file per subgraph, each tested on its own

## Before you start

You should have finished [week 10](../week10_retrieval_rag/README.md). The capstone uses week 8's turn and week 10's rules expert, so both capstones need to pass their tests.

### Which model this week

Keep the model you used in week 10. If you use Ollama, that's `qwen3:8b`, the model this week was tested with. Most of the week needs no model at all: only one demo on day 4, one exercise each on days 2 and 4, and the capstone use it. The tests use fake models, as always.

There's nothing new to install. From the top of the repo, check everything works:

```bash
uv run pytest week11_subgraphs --solutions
```

The last line of the output should say `35 passed`. Then start with [day 1](day1_a_graph_as_a_node/README.md).
