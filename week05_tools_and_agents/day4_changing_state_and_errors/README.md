# Day 4: Changing state, and when tools go wrong

**Today:** tools that change the graph's state, the three ways a tool call goes wrong, and how to test an agent.
**Time:** about 55 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week05_tools_and_agents/day4_changing_state_and_errors
```

So far, tools have only looked things up. A game needs tools that **change** things: spend gold, pick up a key, move the hero. Today's tools change the graph's state, and you'll make sure they fail gracefully.

---

## Learn: tools that change the state

**Open `demos/the_purse.py` in your editor.** Run it:

```bash
uv run demos/the_purse.py
```

```
You:        Buy me a meat pie for 3 gold, and then a fur cloak for 9 gold.
Agent asks: [('count_gold', {})]
Tool says:  The purse holds 10 gold.
Agent asks: [('spend', {'item': 'meat pie', 'amount': 3})]
Tool says:  Paid 3 gold for the meat pie. 7 gold left.
Agent asks: [('spend', {'item': 'fur cloak', 'amount': 9})]
Tool says:  Not enough gold for the fur cloak. The purse holds 7 gold.
Agent:      You bought a meat pie, but the fur cloak costs 9 gold and you only have 7 left.
Gold left: 7
```

The numbered comments match these points:

1. **The state** is `MessagesState` plus a `gold` key. The graph is yesterday's hand-built loop, so it can have any state you like.
2. **A tool can read the state** as `runtime.state`. Its type is `ToolRuntime[Context, PurseState]`: the context, then the state.
3. **To change the state, a tool returns a `Command`**, just like a node did in week 3. The `update` must include a `ToolMessage` for this call, with `tool_call_id=runtime.tool_call_id`, because the model is waiting for an answer to its request. Leave it out, and LangGraph stops with an error.
4. **A failure you expect isn't an error.** Not enough gold is a normal part of the game. The tool returns a plain message, the state doesn't change, and the model reads the message and tells the player.

Notice who decided the cloak was too expensive. Not the model: your `spend()` tool did, with an `if`. That's last week's lesson again. The model chooses what to try. Your code decides what happens.

## Do: exercise 1, the satchel

**Open `exercises/ex1_the_satchel.py`.** Write the `pick_up` and `drop` tools. Each returns a `Command` when it works, and a message when it can't. The agent loop is done.

```bash
uv run pytest -k ex1
```

Then ask for some packing:

```bash
uv run exercises/ex1_the_satchel.py
```

## Learn: when a tool goes wrong

You've seen the first way already. Here are all three:

| What happens | Example | What to do |
|---|---|---|
| **Something you expected** | Not enough gold, a locked door, a full satchel | Return a message. The model reads it and tells the player. |
| **The model sends bad arguments** | `hour='dusk'` when the tool wants a number | Nothing. `ToolNode` sends the error back to the model, which usually fixes it and tries again. |
| **A bug in your tool** | A sum that divides by zero | Let it crash, so you find it and fix it. |

**Open `demos/tool_errors.py` in your editor.** It uses fake models, so it doesn't need `.env`. Run it:

```bash
uv run demos/tool_errors.py
```

```
Section 1: Error invoking tool 'light_lamp' with kwargs {'street': 'Mill Lane', 'hour': 'dusk'} with error:
Section 1: The lamp on Mill Lane is lit at 19:00.
Section 2: the run stopped with ZeroDivisionError division by zero
Section 3: Error: ZeroDivisionError('division by zero')
```

1. **Bad arguments.** The fake model sends `'dusk'` for an `int`. `ToolNode` checks the arguments against the type hints, and sends the error back as a `ToolMessage`. Then the model tries again with `19`, and it works.
2. **A bug.** `ring_bell(times=0)` divides by zero. By default, `ToolNode` lets that error stop the run, which is what you want while you're building: you see the bug at once.
3. **`ToolNode(tools, handle_tool_errors=True)`** sends **every** error back to the model as a message, and the run carries on. That keeps a game running for players, but it hides bugs too, so if you use it, keep an eye on your logs.

The demo also shows a small `FakeToolModel` class. `GenericFakeChatModel` from week 4 can't bind tools, so this one adds a `bind_tools()` that does nothing. The `fake_model` fixture in `conftest.py` does the same, plus the extras from week 4.

## Learn: testing an agent

Testing an agent works just like week 4: a fake model gives replies you chose. The new part is that a reply can be a **tool call**, so a test can act out the whole loop: "the model asks for `pick_up('rope')`, then says 'Done.'". Then you check what **your** code did with it:

- The state changed the right way (the satchel holds the rope).
- The tool's result went back to the model (the `ToolMessage` says what you expect).
- A failure left the state alone, and said why.
- The loop ended when the model stopped asking for tools.

You still never test what a real model will say or which tool it will choose. That's up to the model. You test that whatever it chooses, your code does the right thing.

You can also call a tool on its own with `.invoke()`, as on day 1, unless it takes a `runtime`. Those need a graph to run in, so the tests run them through one.

## Do: exercise 2, test the satchel

**Open `exercises/ex2_test_the_satchel.py`.** A smaller satchel is done at the top. Below it are a fake model that can call tools, a helper that runs the graph, one finished check as an example, and two checks for you to write.

As in week 4, the tests run your checks twice: on the real satchel, where they must pass, and on broken copies, where they must **catch the bug**.

```bash
uv run pytest -k ex2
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

1. A tool reads the state through `runtime.state`, and changes it by returning a `Command`.
2. The `Command`'s update must include a `ToolMessage` for the call, with `tool_call_id=runtime.tool_call_id`.
3. Expected failures are messages, not errors. The model reads them and tells the player.
4. `ToolNode` sends bad arguments back to the model to fix. Bugs crash, unless you set `handle_tool_errors=True`.
5. Test an agent with fake tool calls, and check what your code did: the state, the results, the failures.

**Tomorrow:** the capstone. Lanternfell gets a game master.
