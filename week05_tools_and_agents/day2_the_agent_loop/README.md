# Day 2: The agent loop

**Today:** the loop that lets a model keep using tools until it's done, built as a graph, then with LangGraph's ready-made pieces.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week05_tools_and_agents/day2_the_agent_loop
```

Yesterday you did one round by hand: the model asks for tools, your code runs them, the model answers. But often the model needs to see one result before it knows what to do next. "Roll a d20, and if it's under 10, roll again" needs the first roll before it can decide on the second.

The fix is a loop: ask the model, run any tools it wants, and ask again, until it stops asking for tools. A model running in that loop is called an **agent**. And a loop is something you already know how to build. It's week 3's router pointing back.

---

## Learn: the loop as a graph

```mermaid
graph TD
    START([START]) --> agent
    agent -->|asked for tools| tools
    agent -->|answered| END([END])
    tools --> agent
```

**Open `demos/agent_loop.py` in your editor.** Run it:

```bash
uv run demos/agent_loop.py
```

```
You:        Roll a d20. If it comes up under 10, roll it again. Then tell me how I did.
Agent asks: [('roll_dice', {'sides': 20})]
Tool says:  7
Agent asks: [('roll_dice', {'sides': 20})]
Tool says:  15
Agent:      A 7 at first, so you rolled again and got a 15. Not bad at all!
```

Your rolls will differ, and so might the model's choices. The numbered comments match these points:

1. **The `agent` node** is week 4's chat node with the tools bound. It adds the model's reply to `messages`.
2. **The router** looks at the last message. If it has tool calls, go to `'tools'`. If not, the model has answered, so go to `END`.
3. **`ToolNode`** is a ready-made node from LangGraph. It runs every tool call in the last message, and adds a `ToolMessage` for each. It's yesterday's `run_tool_calls()`, done for you.
4. **The edge from `tools` back to `agent`** makes the loop. The model sees the results, and decides again.
5. **Every step is in the messages.** The state is the whole conversation: the question, each request, each result, and the answer. `run_and_show()`, from `hollowmere/show.py`, prints each new message as soon as its step finishes, so you watch the loop happen instead of waiting for the end. It's `stream(stream_mode='values')` from week 1, day 3, and the rest of this week uses it too.

**If the agent stops after one roll** and its answer ends with something like `{"name": "roll_dice", ...}`, the model wrote the tool call as text instead of making it. Your code is fine: a reply with no real tool calls ends the loop, exactly as it should. Small models like `llama3.2` do this a lot, so switch to a bigger one, as the [week overview](../README.md#before-you-start) explains.

Notice the system prompt asks the model to roll "one roll at a time". The model can ask for several tools in one reply, and `ToolNode` runs them all. But here the second roll depends on the first, so they mustn't happen together.

## Do: exercise 1, the alchemist

**Open `exercises/ex1_the_alchemist.py`.** The tools are done. Write the `alchemist` node, the `route_after_alchemist` router, and `build_graph()`. It's the loop from the demo, with an alchemist who checks her shelf before she brews.

```bash
uv run pytest -k ex1
```

Then ask her for something:

```bash
uv run exercises/ex1_the_alchemist.py
```

## Learn: tools_condition, and a step limit

Every agent loop needs the same router, so LangGraph has one ready-made: **`tools_condition`**, from `langgraph.prebuilt`. It returns `'tools'` if the last message has tool calls, and `END` if not, exactly like yours. So these two lines do the same job:

```python
builder.add_conditional_edges('agent', route_after_agent)
builder.add_conditional_edges('agent', tools_condition)
```

It expects the tool node to be called `'tools'`, which is why the demo used that name.

One more thing. **A model decides when the loop ends**, and a model can get stuck: checking the same thing again and again, or asking for a tool that keeps failing. Small local models do this more often. You already have the answer from week 3: the **recursion limit**. Each trip round the loop is two steps (`agent`, then `tools`), and when the limit runs out, LangGraph raises `GraphRecursionError`. Catch it, and give the player a sensible message instead of a crash.

## Do: exercise 2, the night watch

**Open `exercises/ex2_the_night_watch.py`.** The `watchman` node is done. Write `build_graph()` with `tools_condition`, then `ask()`, which runs the graph with a recursion limit and gives up gracefully.

```bash
uv run pytest -k ex2
```

One test gives the watchman a fake model that checks the north gate forever. Your `ask()` should give up, and say so.

Then send the watchman on his rounds:

```bash
uv run exercises/ex2_the_night_watch.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. An agent is a model in a loop: it calls tools, sees the results, and decides again, until it answers.
2. The loop is a graph: an agent node, a tools node, a router, and an edge back.
3. `ToolNode` runs every tool call in the last message, and adds the `ToolMessage`s.
4. `tools_condition` is the ready-made router: `'tools'` or `END`.
5. The model decides when to stop, so set a recursion limit and catch `GraphRecursionError`.

**Tomorrow:** the prebuilt agent, which builds this whole loop in one line, and tools that know who's asking.
