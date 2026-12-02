# LangGraph: A hero's journey

Go from zero to hero with LangGraph. You don't need to know anything about LangGraph or AI agents to start, only Python. You learn by building a game, a little at a time, every day. You start with a hero creator and finish with a deployed, multi-agent AI system.

The main course is 16 weeks of five short days, about 65 hours in all. After that come three expert challenges modelled on real work, at about 8 to 12 hours each. You pick two.

## Take the course in your web browser

The course runs in your web browser. It lists every week and day down the side, runs the quizzes, and keeps track of what you've finished. Getting there takes three steps.

**1. Install uv.** [uv](https://docs.astral.sh/uv/) runs Python and installs everything the course needs.

On macOS or Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then close and reopen your terminal.

**2. Get the course.**

```bash
git clone https://github.com/sodoherty-ai/LangGraphTraining.git
cd LangGraphTraining
```

**3. Start the course.**

```bash
uv run browse.py
```

The first time, uv downloads Python and installs everything, which takes a minute. Then your browser opens at `http://127.0.0.1:8090` on the first page, Start here. Keep the terminal open while you read, and press **Ctrl+C** in it when you've finished.

## Weeks

| Week | Topic | What Grafholt gains | Status |
|---|---|---|---|
| 1 | [Graphs without an LLM](week01_graphs_without_llm/README.md) | A hero creator | Ready |
| 2 | [State in depth](week02_state_in_depth/README.md) | An inventory and adventure log | Ready |
| 3 | [Branching and loops](week03_branching_and_loops/README.md) | A map to explore | Ready |
| 4 | [Adding an LLM](week04_adding_an_llm/README.md) | An AI narrator | Ready |
| 5 | [Tools and agents](week05_tools_and_agents/README.md) | A game master with tools | Ready |
| 6 | [Persistence and time travel](week06_persistence/README.md) | Save slots and undo | Ready |
| 7 | [Human in the loop](week07_human_in_the_loop/README.md) | The game asks you what to do | Ready |
| 8 | [Long-term memory](week08_long_term_memory/README.md) | Characters who remember you | Ready |
| 9 | [Streaming and async](week09_streaming_and_async/README.md) | Live narration in a web page | Ready |
| 10 | [Retrieval (RAG)](week10_retrieval_rag/README.md) | A rules expert for players | Ready |
| 11 | [Subgraphs](week11_subgraphs/README.md) | A game made of parts, with the rules expert mid-game | Ready |
| 12 | [Multi-agent systems](week12_multi_agent/README.md) | Regulars at the inn who talk and hand off | Ready |
| 13 | [Parallelism and map-reduce](week13_parallelism/README.md) | A nightly report on every game played | Ready |
| 14 | [Reliability and the Functional API](week14_reliability/README.md) | Survives outages and crashes | Ready |
| 15 | [Observability and evaluation](week15_evals/README.md) | Proof the AI plays fair | Ready |
| 16 | [Deployment](week16_deployment/README.md) | Grafholt goes live | Ready |
| + | [Expert challenges](expert_challenges/README.md) | Research agent, incident responder, claims pipeline | Ready |

The full outline, with what each week covers, is in [COURSE_PLAN.md](COURSE_PLAN.md).

## Licence

This course is free to use, share and build on, and you may sell what you build with it. Two licences cover it:

- **The code** is under the [MIT licence](LICENSE): the `grafholt` package, and every demo, exercise, solution, test, script and container file. Use it in anything you like, including paid work, as long as the copyright notice stays with it.
- **Everything else** is under [Creative Commons Attribution-ShareAlike 4.0](LICENSE-CONTENT): the lessons, READMEs, quizzes, course plan and the data written for the challenges. You may copy, adapt and sell it, as long as you credit Simon O'Doherty (sodoherty-ai), link to this course, say what you changed, and release your version under the same licence.

One exception: the Wikipedia articles saved in `expert_challenges/a_deep_research/data/articles/` belong to their Wikipedia authors, under CC BY-SA 4.0. [That folder's README](expert_challenges/a_deep_research/data/README.md) says where each comes from.
