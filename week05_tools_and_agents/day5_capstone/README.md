# Day 5 capstone: the game master

**Today:** Lanternfell gets a game master: a model with tools, which plays out whatever the player types.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week05_tools_and_agents/day5_capstone
```

Last week, the model turned the player's words into **one** command, and the game played it. That works for "go north". It doesn't work for "buy a torch, then head into the woods", or "if I'm hurt, drink a potion". Those need a model that can look at the game, act, see what happened, and act again. That's an agent.

When you're done, you can play something like this (your game master's words will differ):

```
You are at the North Gate. Ways out: north.
HP 24 | Gold 34 | sword x1, potion x1
> buy a torch, then head into the woods and look for anything useful
  > buy torch
    You buy a torch for 5 gold.
  > go north
    You go north to the Whispering Wood.
You hand over five gold for a torch, then slip beneath the whispering trees.
The path forks east towards the Old Ruins, where something metal glints
among the fallen stones.
```

## The big idea: the model chooses, the tools decide

The game master gets six tools. One looks, and five act:

| Tool | What it does |
|---|---|
| `look` | Says where the hero is, the ways out, their HP, gold and bag, and the shop's prices |
| `go`, `search`, `buy`, `use`, `rest` | Each plays one action with week 3's `explore.py` |

The model chooses which tools to call, in what order, and how to describe what happened. But every action goes through `explore.py`, exactly as you wrote it in week 3. The model still can't open a locked door, invent gold, or walk through a wall. It can only **try**, and `explore.py` says what happens.

## Where the code goes

Your code goes in a new file, **`lanternfell/game_master.py`**, at the top of the repo. It's already there, with the prompt, the state, the context, a `play()` helper, and `take_turn()`. You write the tools, the agent node, and the graph.

It **reuses** week 3's `explore.py`: `play()` calls its `take_turn()` to play each action. So the week 3 capstone needs to pass its tests.

## The graph you're building

```mermaid
graph TD
    START([START]) --> game_master
    game_master -->|asked for tools| tools
    game_master -->|answered| END([END])
    tools --> game_master
```

It's day 2's loop. The state is `MessagesState` plus the `explorer` (week 3's whole game, as one value), and the model goes in the `Context`.

Why not `create_agent()`? It could do it. But the game keeps its own `explorer` in the state, and next week you'll add more to this graph. Building the loop yourself keeps every part in view.

## Step 1: look

A tool that reads `runtime.state['explorer']` and describes it in three lines. Its instructions are in comments inside the function, because its docstring is for the model.

```bash
uv run pytest -k step1
```

## Step 2: the action tools

**Read `play()` first.** It's done for you. It takes a command, like `'go north east'`, plays it with `explore.py`, and returns a `Command` that saves the new explorer and sends the new log lines back to the model, as a `ToolMessage`. It also does two safety checks:

- If the adventure is over, nothing more happens.
- If the model asks for two actions in one reply, only the first is played. `ToolNode` runs a reply's tool calls side by side, all from the same state, so two moves at once would each miss the other's changes. The second gets a message asking the model to try again, which it does on its next trip round the loop.

Then write the five tools: `go`, `search`, `buy`, `use` and `rest`. Each one is a single line that calls `play()`. Their **docstrings** are the real work: they're how the model knows which tool does what, and what to put in `directions` or `item`.

```bash
uv run pytest -k step2
```

## Step 3: game_master

The agent node: bind `TOOLS`, send `GAME_MASTER_PROMPT` as a `SystemMessage`, then the messages. Read the prompt at the top of the file. It tells the model to use one tool at a time, and never to invent anything the tools didn't say.

```bash
uv run pytest -k step3
```

## Step 4: build_graph

Day 2's loop, with `tools_condition`, `context_schema=Context`, and a `RetryPolicy` on `game_master`, as last week.

```bash
uv run pytest -k step4
```

`take_turn()` is done. It streams the graph, as on day 2, and with `show_steps=True` it prints each action the moment it's played (the lines starting with `>`), before the game master tells the story. It starts each turn with only what the player typed, so the conversation (and the cost) doesn't grow forever. The game master can always call `look` to see where things stand. It also sets a recursion limit, so a game master that never stops gives up politely. One of the step 4 tests checks that.

When every test passes:

```bash
uv run pytest
```

## Play it

The game's `__main__.py` needs this week's version. Copy it over yours, from this day's folder:

```bash
cp solutions/lanternfell/__main__.py ../../lanternfell/__main__.py
```

Then from the top of the repo:

```bash
uv run -m lanternfell
```

Try asking for several things at once. Try "rest until I'm healthy". Try heading east from the crypt without the key, however you ask.

**On Ollama:** small models find agents harder than single calls. They sometimes call a tool they don't need, or keep calling `look`. The game copes, because the tools and the recursion limit keep it safe, but the story may wander. If it does, check you've switched to a bigger model, as the [week overview](../README.md#before-you-start) suggests, or try another provider.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **A dice tool.** Add `roll_dice(sides)`, and tell the game master to roll for anything risky the player tries that the game has no rule for, like climbing a wall. The game still decides what's possible. The dice only add drama.
2. **Fewer tokens.** `look` is called a lot. Put the same three lines into the system prompt at the start of each turn, and see if the game master still needs the tool.
3. **A shopkeeper who haggles.** Give `buy` a `max_price` argument, and refuse the sale if the price is higher.

## This week you learned

1. A tool is a function plus a description. The model asks for it, and your code runs it.
2. An agent is a model in a loop with tools. `ToolNode` and `tools_condition` build it, and `create_agent()` builds the whole thing.
3. Facts the model mustn't choose, like who the player is, come from the context, through `ToolRuntime`.
4. A tool changes the state by returning a `Command` with a `ToolMessage`. Expected failures are messages, bugs are errors.
5. The model chooses what to try. Your code decides what happens.

**Next week:** persistence. The game remembers where you were, even after you quit, and you can undo a move.
