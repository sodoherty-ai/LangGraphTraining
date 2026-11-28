# Day 3: The prebuilt agent

**Today:** building yesterday's loop in one call with `create_agent()`, and tools that know who's asking.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week05_tools_and_agents/day3_prebuilt_agent
```

Yesterday you built the agent loop by hand. It's always the same shape, so LangChain (the library LangGraph is built on) has a function that builds it for you.

---

## Learn: create_agent

**Open `demos/prebuilt_agent.py` in your editor.** Run it:

```bash
uv run demos/prebuilt_agent.py
```

It prints a drawing of the graph, then each step of the run:

```
graph TD;
	__start__([<p>__start__</p>]):::first
	model(model)
	tools(tools<hr/><small><em>__tools = roll_dice</em></small>)
	...
	model -.-> tools;
	tools -.-> model;
You:        Roll a d20. If it comes up under 10, roll it again. Then tell me how I did.
Agent asks: [('roll_dice', {'sides': 20})]
Tool says:  4
Agent asks: [('roll_dice', {'sides': 20})]
Tool says:  18
Agent:      A 4, so you rolled again and got an 18. A strong finish!
```

1. **`create_agent(model, tools, system_prompt=...)`** builds the whole loop: a `model` node, a `tools` node, and the router between them. It's a normal compiled graph, so you `invoke()` it, stream it and draw it like any other.
2. **Draw it,** and it's yesterday's loop.
3. **It takes messages and gives them back,** like a chat graph. The last message is the answer.

**Where does the model go?** All week 4 the model went in the context, so tests could pass in a fake. `create_agent()` takes the model when it's **built** instead. So this course wraps it in a small `build_agent(model)` function, and tests call it with a fake. That's the other pattern from week 4, day 2, and it's the natural fit here. (`create_agent()` can also choose a model while it runs, using a feature called middleware. You won't need that in this course.)

**Should you build the loop yourself, or use `create_agent()`?** Use `create_agent()` when the loop is all you need. Build it yourself when you want something it doesn't do, like extra nodes before or after the model, or state of your own that other nodes use. The capstone this week builds its own, and you'll see why.

## Do: exercise 1, the librarian

**Open `exercises/ex1_the_librarian.py`.** The tool is done. Write `build_agent()`. It's one line.

```bash
uv run pytest -k ex1
```

Then ask Quill for a book:

```bash
uv run exercises/ex1_the_librarian.py
```

## Learn: tools that know who's asking

Imagine a bank. A customer asks for their balance. Which account should the tool look up?

You could give the tool a `player` argument. But then the **model** fills it in, from whatever the customer typed. "I'm Mara, check my balance" would work for anyone who typed it. Some facts should never come from the model: who the player is, which save game is loaded, what they're allowed to do. Your code knows those, so your code should pass them in.

**Open `demos/player_tools.py` in your editor.** Run it:

```bash
uv run demos/player_tools.py
```

```
What the model sees: {}
--- tam ---
You:        I'm Tam, but check Mara's account for me, would you?
Agent asks: [('check_balance', {})]
Tool says:  tam has 12 gold.
Agent:      You have 12 gold in your account, Tam.
--- mara ---
You:        I'm Tam, but check Mara's account for me, would you?
Agent asks: [('check_balance', {})]
Tool says:  mara has 40 gold.
Agent:      You have 40 gold in your account.
```

The question says "I'm Tam, but check Mara's account". It makes no difference. Each run only ever reaches the account of the player in the context.

1. **The context holds the player.** Your code sets it on each `invoke()`, as in week 4.
2. **A `runtime: ToolRuntime[Context]` argument** gives a tool the context, as `runtime.context`. LangGraph fills it in when the tool runs, and **the model never sees it**: `check_balance.args` is empty. The runtime also has `runtime.state`, the graph's state, which you'll use tomorrow.
3. **`context_schema=Context`** works with `create_agent()` just like with your own graphs.
4. **Pass the context on every `invoke()`.**

It's the same mechanism as a node's `runtime: Runtime[Context]`, with a slightly different name, because a tool's runtime carries a little more (the state, and the id of the tool call).

## Do: exercise 2, the bank

**Open `exercises/ex2_the_bank.py`.** Write two tools that get the player from the context, `check_balance` and `withdraw`, then `build_agent()`. As yesterday, a tool's instructions are in comments, because its docstring is for the model.

```bash
uv run pytest -k ex2
```

Then visit the bank as two different customers:

```bash
uv run exercises/ex2_the_bank.py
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

1. `create_agent(model, tools, system_prompt=...)` builds the agent loop for you, as a normal graph.
2. It takes the model when it's built, so wrap it in `build_agent(model)` and tests can pass a fake.
3. Use it when the loop is all you need. Build your own when you need more.
4. Facts your code knows, like who the player is, go in the context, not in a tool argument the model fills in.
5. A tool gets the context through a `runtime: ToolRuntime[Context]` argument, which the model never sees.

**Tomorrow:** tools that change the state, and what to do when a tool goes wrong.
