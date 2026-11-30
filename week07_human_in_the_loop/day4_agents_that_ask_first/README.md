# Day 4: Agents that ask first

**Today:** a tool that asks the player before it does anything risky, and breakpoints for watching an agent step by step.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week07_human_in_the_loop/day4_agents_that_ask_first
```

In week 5 the model chose which tools to use, and your code decided what each tool actually did. Today a tool can also stop and ask the player first. The model is back today, so the demos need your `.env`, as in week 5. The tests use fake models, as always.

---

## Learn: a tool that asks

**Open `demos/careful_bank.py` in your editor.** Run it, and talk to the clerk. Ask for something specific, like `I need 50 gold, please.` The clerk remembers the conversation, so if it asks you something, just answer. Press Enter on an empty line to leave:

```bash
uv run demos/careful_bank.py
```

```
Talk to the clerk, for example: I need 50 gold, please.
Press Enter on an empty line to leave. The bank closes after 5 turns.

You say: I need 50 gold, please.
You:        I need 50 gold, please.
Clerk asks: [('withdraw', {'amount': 50})]

The clerk asks: Take 50 gold out of your account? (yes or no) yes
Tool says:  Took out 50 gold. 50 gold is left.
Clerk:      Here are your 50 gold. You have 50 left in your account.

You say:
Gold left in the bank: 50
```

Your clerk's words will differ, and it may check your balance first. If you only say `money`, it will probably ask how much: type an amount on the next line. Run it again and answer `no`, then ask for 10 gold. The conversation stops after five turns, so it can't run for ever (day 3's rule). The numbered comments match these points:

1. **`interrupt()` works inside a tool**, just as it does in a node. A tool runs inside the agent's tools node, so the pause is in that node. Ask before anything that can't be taken back, and only when it matters: 10 gold goes ahead without a question.
2. **The agent needs a checkpointer.** `create_agent()` takes `checkpointer=`, just like `compile()`.
3. **The run stops inside the tools node.** `run_and_show()` returns the state, with the question in `'__interrupt__'`, as `invoke()` would. The program shows it to you and waits for your answer.
4. **Resume with `Command(resume=answer)`**, and the same config. `run_and_show()` accepts a `Command` too. Only the tools node runs again, so the tool asks, gets your answer, and carries on. The model isn't asked again, so it costs nothing extra.
5. **A no is just a tool result.** The tool returns a message saying nothing was taken out, and the model reads it and tells you, like any other result.

Remember yesterday's rules: the tool runs again from its first line on resume. Here the tool does nothing before it asks, and takes the gold out only after a yes.

## Do: exercise 1, the smithy

**Open `exercises/ex1_the_smithy.py`.** The smith's apprentice forges what customers ask for, but anything costly needs a yes first. Write the `forge` tool, then `build_agent()`. The tool's docstring is for the model, so your instructions are in comments inside it, as in week 5.

```bash
uv run pytest -k ex1
```

Then order something, like `A sword, please.` As at the bank, you can keep talking until you press Enter on an empty line:

```bash
uv run exercises/ex1_the_smithy.py
```

## Learn: breakpoints

Sometimes you're the one who wants to pause the agent: it's doing something odd, and you want to see each step it takes. You could add `print()` calls, or `interrupt()` everywhere, but there's a simpler way. A **breakpoint** pauses the graph before (or after) a node, every time, without changing any code inside it.

**Open `demos/step_through.py` in your editor.** Run it:

```bash
uv run demos/step_through.py
```

```
You: Do we have more arrows than rope? And any torches?
Paused before ('tools',) with [('count_stock', {'item': 'arrows'})]
Press Enter to let it run...
Paused before ('tools',) with [('count_stock', {'item': 'rope'})]
Press Enter to let it run...
Paused before ('tools',) with [('count_stock', {'item': 'torches'})]
Press Enter to let it run...
Quartermaster: We have 120 arrows and 6 rope, so more arrows, but no torches.
```

Your model may ask for several items in one step. The numbered comments match these points:

1. **`interrupt_before=['tools']`** pauses before the tools node, every time it's about to run. `interrupt_after` pauses just after a node instead. `create_agent()` takes both, and so does `compile()` for your own graphs. `create_agent()`'s nodes are named `'model'` and `'tools'`.
2. **There's no question.** The run just stops, and `invoke()` returns the state so far. There's nothing in `'__interrupt__'`, so check `get_state(config).next` to see where it stopped.
3. **While it's paused, look at the state.** The last message is the model's reply, holding the tool calls it's about to make. You could even change the state with `update_state()`, from week 6.
4. **`invoke(None, config)` carries on**, to the next breakpoint or the end. That's the same `None` as week 6's replay: no new input, carry on from the save.

| | `interrupt()` | A breakpoint |
|---|---|---|
| Where it goes | inside a node or tool, in your code | `interrupt_before` or `interrupt_after`, when you compile |
| When it stops | when your code decides it should | before or after that node, every time |
| How to carry on | `Command(resume=answer)` | `invoke(None, config)` |
| What it's for | asking a person something | watching and debugging |

## Do: exercise 2, watch the scout

**Open `exercises/ex2_watch_the_scout.py`.** The scout has been giving odd answers. Write `build_agent()` with a breakpoint before its tools, then `waiting_calls()`, which reads what it's about to do, and `step()`, which lets it take one more step.

```bash
uv run pytest -k ex2
```

Then follow the scout:

```bash
uv run exercises/ex2_watch_the_scout.py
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

1. `interrupt()` works inside a tool. The agent pauses in its tools node, and `create_agent()` needs a `checkpointer=`.
2. Resuming runs only the tools node again, so the model isn't asked twice.
3. A no is returned as an ordinary tool result, and the model tells the player.
4. `interrupt_before` and `interrupt_after` are breakpoints: they pause before or after a node every time, with no code inside it.
5. Carry on from a breakpoint with `invoke(None, config)`. Use breakpoints for debugging, and `interrupt()` for asking people.

**Tomorrow:** the capstone. Lanternfell's game master asks you before anything risky.
