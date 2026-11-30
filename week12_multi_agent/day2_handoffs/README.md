# Day 2: Handoffs

**Today:** let agents pass the conversation to each other, with a handoff tool that returns a `Command`. No supervisor needed.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week12_multi_agent/day2_handoffs
```

You'll need week 3's `Command`, which lets a node choose where to go next, and week 5's tools that return a `Command`, with a `ToolMessage` and `runtime.tool_call_id`. Today's demo needs a model in `.env`. The tests use fakes.

## Who decides who goes next?

Yesterday, a supervisor decided. Every turn went through her, and each choice cost a model call. That suits a job with clear parts, handed out by someone in charge.

But think of a market. You walk up to the baker and ask about cheese. The baker doesn't fetch a manager. She points you to the cheesemaker's stall. A **handoff** is that: the agent you're talking to decides, by itself, that another agent should take over, and passes the conversation on. No one sits in the middle.

The agent hands off by calling a tool, like any other tool call. The tool's result is a `Command`, telling the graph to go to the other agent.

---

## Learn: the market

**Open `demos/the_market.py` in your editor.** Two stalls: Hilde the baker, and Oskar the cheesemaker. Customers come to the baker's stall first. Each stallholder has a price tool, and a handoff tool to send a customer to the other stall. Run it:

```bash
uv run demos/the_market.py
```

```
Customer: Good morning! What does a loaf of rye bread cost?
  baker calls bread_price
    (rye: 3 gold.)
  baker: Good morning! A loaf of rye bread costs 3 gold. Would you like to purchase any?

Customer: Hello! How much is a wedge of goat cheese?
  baker calls transfer_to_cheesemaker
    (Passed to the cheesemaker. You are the cheesemaker now: answer the customer yourself, with your own tools.)
  cheesemaker calls cheese_price
    (goat: 6 gold a wedge.)
  cheesemaker: A wedge of goat cheese costs 6 gold. Would you like to purchase any?
```

The first customer wants bread, so the baker answers. The second wants cheese, so the baker calls `transfer_to_cheesemaker`, and the cheesemaker takes over. Your run will be worded differently. The numbered comments match these points:

1. **`make_handoff(agent_name)` makes a handoff tool** for each agent you can hand off to, named like `transfer_to_cheesemaker`. `@tool('name', description=...)` sets the tool's name and description, since the inner function's own name would be the same for every one. The tool's only argument is `runtime`, so the model calls it with no arguments.
2. **A cap.** Two agents could pass a customer back and forth forever, each sure the other should answer. `handoffs_so_far()` counts the handoffs since the customer last spoke. At `MAX_HANDOFFS`, the tool returns a plain string instead, telling the agent to answer itself. A string from a tool is an ordinary tool result, as in week 5.
3. **The `ToolMessage`.** The agent called a tool, so it's waiting for an answer, with the call's id, as in week 5's day 4. It's named after the tool, which is how `handoffs_so_far()` finds it. Its text is the first thing the cheesemaker reads, so it's written as a note to him: "Passed to the cheesemaker. You are the cheesemaker now: answer the customer yourself, with your own tools." The cheesemaker sees the baker's tool call as if he'd made it himself, because to a model every earlier AI message is its own. Without the note, a small model often just says it has passed you on, and stops.
4. **`Command(goto=agent_name, graph=Command.PARENT, update=...)`**. The tool runs inside the baker's agent, which is a subgraph. `graph=Command.PARENT` means "go to this node in the graph one level up", the market. The update carries two messages up with it:
   - **the agent's own message that called the tool**, the last one in `runtime.state['messages']`. It's in the baker's state, but the market hasn't got it yet. Leave it out, and the cheesemaker would see an answer to a call that nobody made. Most models stop with an error at that.
   - **the `ToolMessage`**, the answer to that call.
5. **`destinations=('cheesemaker',)`** on `add_node()`. No edge goes from the baker to the cheesemaker: the `Command` decides. In week 3, a node's return type told LangGraph where a `Command` could go. An agent made with `create_agent()` has no return type to read, so `destinations=` says it instead. It's only used to draw the graph, but keep it accurate.
6. **The edges.** Customers start at the baker's. An agent that answers without handing off is done, so each agent has an edge to `END`.

The cheesemaker sees the whole conversation: the customer's question, the baker's handoff, and its answer. Both agents share one list of messages, as yesterday.

Look at the prompts too. Each one says to **call** the handoff tool, and never just tell the customer to go elsewhere. Without that, a model is happy to say "please visit the cheesemaker" and stop, which sounds polite but hands nothing over.

### Handoffs or a supervisor?

| | Supervisor | Handoffs |
|---|---|---|
| Who decides | one agent in the middle | the agent that's talking |
| Model calls | one extra for every choice | none extra: a handoff is a tool call the agent makes anyway |
| Best when | someone should plan the whole job | each agent knows when a question isn't its own |
| Watch out for | choosing badly, or never saying done | passing back and forth: cap it |

## Do: exercise 1, the stables

**Open `exercises/ex1_the_stables.py`.** The stablehand hires out horses, and the farrier shoes them. Write `make_handoff()`, with the cap, by following its docstring.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it, with your model:

```bash
uv run exercises/ex1_the_stables.py
```

## Do: exercise 2, the apothecary

**Open `exercises/ex2_the_apothecary.py`.** The herbalist sells herbs, and the healer treats wounds. The handoff tools are done for you. Write `build_graph()`, with `destinations=`.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_apothecary.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A handoff lets the agent that's talking pass the conversation to another agent, with no supervisor.
2. A handoff tool returns `Command(goto=agent, graph=Command.PARENT, update=...)`, to go to another node of the parent graph.
3. The update carries the agent's own tool call and the `ToolMessage` that answers it, so the next agent sees a complete conversation.
4. `destinations=` on `add_node()` lists where an agent can hand off to.
5. Cap the handoffs, so two agents can't pass a conversation back and forth forever.

**Tomorrow:** a conversation that goes on over many turns, where whoever spoke last keeps talking.
