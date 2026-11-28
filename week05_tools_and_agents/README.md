# Week 5: Tools and agents

Last week a model could understand words and write them. This week it can **act**. You'll give it tools, ordinary Python functions it can ask you to run, and put it in a loop where it calls tools, sees the results, and decides what to do next. A model in that loop is an **agent**.

By the end of the week, Hollowmere has a game master. The player types anything, and the game master plays it out with tools. But every action still goes through your week 3 rules.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Tools](day1_tools/README.md) | Write shop tools, then run them for a shopkeeper by hand | 50 min |
| 2 | [The agent loop](day2_the_agent_loop/README.md) | Build an alchemist's loop, then a night watchman who knows when to stop | 50 min |
| 3 | [The prebuilt agent](day3_prebuilt_agent/README.md) | Build a librarian in one line, then a bank that knows who's asking | 45 min |
| 4 | [Changing state, and when tools go wrong](day4_changing_state_and_errors/README.md) | Pack a satchel with tools that change the state, then test it | 55 min |
| 5 | [Capstone: the game master](day5_capstone/README.md) | Hollowmere gets a game master with six tools | 1 hour |

## By the end of the week you'll be able to

- turn a Python function into a tool, with a description the model can use
- read a model's tool calls, run them, and send back the results
- build the agent loop by hand with `ToolNode` and `tools_condition`, or in one line with `create_agent()`
- pass facts like the player's name to tools through the context, where the model can't change them
- write tools that change the graph's state, handle tool failures, and test agents with fake tool calls

## Before you start

You should have finished [week 4](../week04_adding_an_llm/README.md), including setting up a model in `.env`. This week's capstone uses week 3's `explore.py`, so the week 3 capstone should pass its tests too.

This week adds a new package (`langchain`, for the prebuilt agent). From the top of the repo, install it:

```bash
uv sync
```

Then check everything works:

```bash
uv run pytest week05_tools_and_agents --solutions
```

The last line of the output should say `63 passed`. Then start with [day 1](day1_tools/README.md).

**If you use Ollama, switch to `granite4.2` this week.** The default, `llama3.2`, can call one tool, but in an agent loop it often stops halfway: after seeing a tool's result, it writes the next tool call out as text instead of making it, so the loop ends early. In our tests `granite4.2` (about 5 GB) got every agent run right. Download it once, and put its name in `.env`:

```bash
ollama pull granite4.2
```

```
LLM_MODEL=granite4.2
```

If `granite4.2` is too big or too slow for your computer, `qwen3:8b` is the next best choice, though now and then it gives an empty reply. Week 4, day 1 has [the full table of models we tested](../week04_adding_an_llm/day1_talking_to_a_model/README.md#do-choose-a-provider-and-set-it-up). Claude and OpenAI's small models handle agents without trouble.
