# Day 1: Tools

**Today:** what a tool is, how a model asks for one, and how your code runs it and sends back the result.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week05_tools_and_agents/day1_tools
```

This week adds a new package, so install it first:

```bash
uv sync
```

Last week a model could understand words and write words. But it couldn't **do** anything. It couldn't roll a die, look up a price, or check whether a door is locked. This week you give it **tools**: ordinary Python functions it can ask you to run.

---

## Learn: what a tool is

A tool is a function, plus a description the model can read. The model never runs your code. It reads the description, and when it thinks the function would help, it replies with a **request**: "please run `roll_dice` with `sides=20`". Your code runs it, and sends the result back.

That's the whole idea. Everything else this week is about doing it neatly.

**Open `demos/dice_tool.py` in your editor.** It doesn't need `.env`. Run it:

```bash
uv run demos/dice_tool.py
```

```
Name:        roll_dice
Description: Roll dice and return each result. sides is how many sides each die
has, like 6 or 20. count is how many dice to roll.
Arguments:   {'sides': {'title': 'Sides', 'type': 'integer'}, 'count': {'default': 1, 'title': 'Count', 'type': 'integer'}}
Rolled:      [14, 1]
```

The numbered comments match these points:

1. **`@tool`** turns a function into a tool. It reads the function's name, its type hints and its docstring.
2. **This is what the model sees.** The name, the description (your docstring), and the arguments with their types. It never sees the code inside.
3. **You can still run it.** A tool takes its arguments as a dict: `roll_dice.invoke({'sides': 20, 'count': 2})`.

So for a tool, **the docstring is for the model**. Say what the tool does, and what each argument should hold, in plain words. A vague docstring gives you a model that calls the wrong tool, or the right tool with the wrong arguments. Type hints matter too: `sides: int` tells the model to send a number.

**Unlike last week's structured output, tool descriptions reach every provider's model, Ollama included.** Even so, keep telling the model what its job is in a system prompt, as you did last week. The tool descriptions say what each tool does. The system prompt says when to use them.

## Learn: one round with a tool

**Open `demos/one_round.py` in your editor.** Run it:

```bash
uv run demos/one_round.py
```

```
Tool calls: [{'name': 'roll_dice', 'args': {'sides': 20, 'count': 2}, 'id': 'toolu_01...', 'type': 'tool_call'}]
Result:     ToolMessage(content='[16, 3]', name='roll_dice', tool_call_id='toolu_01...')
Reply:      You rolled a 16 and a 3.
```

1. **`bind_tools()`** gives the model a list of tools it may ask for. It returns a model you use exactly like before.
2. **The reply is a request.** `reply.tool_calls` lists what the model wants run: each call has the tool's `name`, its `args`, and an `id`. The reply's text is often empty, because the model isn't talking to the user yet.
3. **Your code runs the tool.** Invoke the tool with the whole call, and you get back a **`ToolMessage`**, holding the result and the call's `id`. The `id` tells the model which request this answers.
4. **Send everything back.** The history now holds the question, the model's request, and the result. Invoke the model again, and it answers using the result.

The order of the messages matters. The model's reply with the tool calls goes first, then one `ToolMessage` for each call. Every provider insists on that.

Did the model roll the dice? No. Your code did, with Python's `random`. The model only chose to. That's what makes tools trustworthy: a model is bad at being random, at sums, and at remembering facts, and your code is good at all three.

## Do: exercise 1, shop tools

**Open `exercises/ex1_shop_tools.py`.** Write `price_of()` and `total_cost()`, then turn them into tools.

For tools, the docstring is for the model. So the instructions for this exercise are in **comments** inside each function, instead of the docstring. When you're done, delete the comments and write a docstring.

```bash
uv run pytest -k ex1
```

Then run the file to see what a model would see:

```bash
uv run exercises/ex1_shop_tools.py
```

## Do: exercise 2, ask the shopkeeper

**Open `exercises/ex2_ask_the_shopkeeper.py`.** The shop's tools are done. Write `run_tool_calls()`, which runs the tools a reply asks for, and `ask()`, which does one round: ask, run the tools, ask again.

```bash
uv run pytest -k ex2
```

The tests use `tool_call()`, a new helper in `conftest.py`. It makes a fake reply that asks for a tool, so `fake_model(tool_call('price_of', item='rope'), 'A rope is 8 gold.')` asks for a tool first, then answers.

Then ask Wren yourself:

```bash
uv run exercises/ex2_ask_the_shopkeeper.py
```

The second question needs **two** prices, a potion and a torch. A model can ask for several tools in one reply, and `run_tool_calls()` runs them all. But what if it needs the result of one tool before it knows which to call next? One round isn't enough. Tomorrow you'll build the loop that fixes that.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A tool is a function plus a description. `@tool` builds the description from the name, the type hints and the docstring.
2. A tool's docstring is for the model. Say what it does and what each argument holds.
3. `bind_tools()` lets a model ask for tools. Its reply's `tool_calls` say which tool, with what arguments.
4. The model never runs anything. Your code runs the tool, and sends a `ToolMessage` back with the call's `id`.
5. Send the model's request, then the results, then invoke the model again for its answer.

**Tomorrow:** the agent loop, so the model can keep using tools until it's done.
