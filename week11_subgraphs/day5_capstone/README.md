# Day 5 capstone: a game made of parts

**Today:** Lanternfell gets a small main graph that decides who handles what the player typed. The game's turn and week 10's rules expert become its subgraphs, so players can ask about the rules in the middle of a game.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week11_subgraphs/day5_capstone
```

Last week's rules expert has one problem: to ask it anything, you quit the game and run `uv run -m lanternfell.rules`. When you're done today, you ask it mid-game, and carry on playing:

```
You are at the North Gate. Ways out: north.
HP 29 | Gold 32 | sword x1, potion x1
> how much is a potion?
  Searching the rulebook...
  Reading what it found...
  Writing an answer...
  Checking the answer against the rules...
Rules expert: A potion costs 12 gold [2].
  See The shop, rule 1

You are at the North Gate. Ways out: north.
HP 29 | Gold 32 | sword x1, potion x1
> what is in the crypt?
  Searching the rulebook...
  Reading what it found...
  Writing an answer...
  Checking the answer against the rules...
Rules expert: The Crypt has a trap. Every time you go in, you lose 6 HP [1].
  See The Crypt, rule 1

You are at the North Gate. Ways out: north.
HP 29 | Gold 32 | sword x1, potion x1
> go north
  > go north
    You go north to the Whispering Wood.
You arrive at the edge of the Whispering Wood, where the trees loom tall and the air feels thick with mystery. The path ahead is shrouded in mist, and you can hear faint whispers echoing through the trees.

You are at the Whispering Wood. Ways out: south, east, north.
HP 29 | Gold 32 | sword x1, potion x1
```

That was `qwen3:8b` with `nomic-embed-text`, the model recommended in week 10. Your game will be worded differently. The `[2]` is the rule's number among the sources the rules expert was given, as in week 10, and the line under it names the rule in the rulebook. Neither question used up a turn.

## The big idea: one small graph on top

Lanternfell already has the parts. Today's graph only joins them:

```mermaid
graph TD
    START([START]) -->|not a question| play_turn
    START -->|ends with ?| ask_rules
    play_turn --> END([END])
    ask_rules --> END
```

Each part joins the way that fits it, using what you learned this week:

| Part | Its state | How it joins | Day |
|---|---|---|---|
| `play_turn`: week 8's turn, with the game master, saves and memories | `MemoryState`, the same as the main graph's | added as a node | 1 |
| `ask_rules`: week 10's rules expert | `RulesState`: a question, rules and an answer | called from a node that translates | 2 |

The rest comes along for free:

1. **Saves and questions.** Only the main graph has a checkpointer, as on day 3. When the game master asks the player something inside `play_turn`, the whole graph pauses, so week 7's `answer()` and `waiting_question()` work as they did.
2. **Progress.** `play()` streams with `subgraphs=True`, as on day 4, and prints the rules expert's steps from inside `ask_rules`.
3. **Undo.** Week 6's `undo()` goes back to the last snapshot with a lower turn number. A rules question doesn't change the turn, so `undo` skips it and takes back your last real move.

Why is the subgraph's node called `play_turn`? That's the name week 6's node had. `new_game()` saves the start of a game with `as_node='play_turn'`, so keeping the name keeps it working.

## Where the code goes

Your code goes in a new file, **`lanternfell/world.py`**, at the top of the repo. It's already there. `WorldContext` and `build_turn_graph()` are done for you. You write the parts marked Step 1 to Step 4. Each one's instructions are in its docstring.

`world.py` is short, because it only does the main graph's job. It imports its parts, and never the other way round, as day 4 said:

- week 8's **`memory.py`**, for `play_turn` and `MemoryState`
- week 10's **`rules.py`**, for the rules expert
- week 7's **`choices.py`** and week 6's **`saves.py`**, which `memory.py` uses too

So those capstones need to pass their tests. The tests for today don't check them again. They check the main graph's own job: which part runs, and what goes in and out.

## Step 1: who handles it?

Write `is_question()` and the router `route_input()`. A question for the rules expert is anything that ends with a question mark. Everything else is a move in the game, for `play_turn`.

```bash
uv run pytest -k step1
```

## Step 2: the rules expert, called from a node

Write the `ask_rules` node. The rules expert has its own state, so the node translates, as on day 2: the player's action goes in as the rules expert's `question`, and its `answer` and `cited` come back out as the game's `reply`.

It needs its own context too, `rules.Context`, with the model and the retriever from the main graph's `WorldContext`. Without a model, it shows the rules that match best, as week 10's `main()` did.

```bash
uv run pytest -k step2
```

## Step 3: the main graph

Write `build_graph()`. Add `build_turn_graph()` as a node named `play_turn`, and `ask_rules` as a node. Route from `START` with `route_input`, using `add_conditional_edges()`. Compile with the checkpointer and the store: only the main graph gets them.

```bash
uv run pytest -k step3
```

## Step 4: play, with the rules expert's progress

Write `play()`. It's day 4's festival: stream with `subgraphs=True`, and use each part's namespace to tell where it came from. Print the rules expert's progress from inside `ask_rules`. From the main graph, keep the reply, or the question the game master is waiting on.

```bash
uv run pytest -k step4
```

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
cd ../..
uv run -m lanternfell
```

Play a few turns, then ask something, like "how much is a potion?" or "what's in the crypt?". Watch the rules expert's steps print, then carry on with your next move. Your saves from earlier weeks still load: the save slots don't know the graph has changed shape.

Without a model in `.env`, the game plays week 3's plain commands, and a question shows the rules that match best.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **A third part.** Add a `help` command, handled by a new node that lists the commands. Give `route_input()` a third answer. Nothing in `play_turn` or `ask_rules` changes.
2. **The rules expert as a node.** `ask_rules` translates because the rules expert has its own state. Try adding `rules.build_graph()` straight in as a node instead, and see what goes wrong: the main graph has no `question` key to give it.
3. **The game master's words.** Stream `'messages'` as well as `'updates'`, as on day 4, and print the game master's words as it writes them. Keep only the pieces from inside `play_turn`, so the rules expert's grading never shows.

## This week you learned

1. A compiled graph can be a node in another graph. When it shares the parent's state, add it straight in. Its own keys stay inside it.
2. When a subgraph has a different state, call it from a node that translates in and out, with its own context.
3. Only the parent gets a checkpointer. A question inside a subgraph pauses the whole run, and you resume it on the parent. `checkpointer=True` lets a subgraph keep its own state between runs.
4. `subgraphs=True` streams from inside every subgraph, and each part's namespace says where it came from.
5. A big project is one file per subgraph, each with its own tests, and a small parent that imports them and translates at the edge.

**Next week:** more than one agent. A director hands scenes to Lanternfell's characters, each an agent with its own goals, and they hand off to each other.
