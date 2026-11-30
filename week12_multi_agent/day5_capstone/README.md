# Day 5 capstone: talk at the Lantern Inn

**Today:** three regulars at the Lantern Inn become agents, each with a goal of their own. A director chooses who answers you, and they hand the conversation to each other. You talk to them in the middle of a game.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week12_multi_agent/day5_capstone
```

Since week 8, Marta the innkeeper has greeted every hero at the Lantern Inn, by the North Gate. But she only says hello. Today the inn fills up. At the North Gate, type `say`, then your words, and the regulars answer:

```
You are at the North Gate. Ways out: north.
HP 22 | Gold 38 | sword x1, potion x1
> say Hello! Is the road north safe?
Brin: The road north leads into the Whispering Wood. It's not safe, but it's not deadly either. You'll find the path tricky, but you'll make it if you're careful.

You are at the North Gate. Ways out: north.
HP 22 | Gold 38 | sword x1, potion x1
> say Wren, will you sing about the Watchtower?
Wren: The Watchtower stands tall against the sky, a sentinel of old. From its peak, the road home is clear, though the wind whispers secrets of those who tried to climb it and never returned. I'd sing of it, yes—though the tale is best told with a cup of ale and a fire burning low. Would you like to hear it?

You are at the North Gate. Ways out: north.
HP 22 | Gold 38 | sword x1, potion x1
> say Marta, what was I asking Brin about?
Marta: You were asking Brin about the safety of the road north. Brin is well-versed in the dangers and the best routes through the wilderness. Would you like me to ask Brin to elaborate?

You are at the North Gate. Ways out: north.
HP 22 | Gold 38 | sword x1, potion x1
> go north
    You go north to the Whispering Wood.
You arrive in the Whispering Wood, a dense forest where the trees seem to murmur secrets in the wind. The path ahead is overgrown, and the air is thick with mist. You can see a faint light coming from the east.

You are at the Whispering Wood. Ways out: south, east, north.
HP 22 | Gold 38 | sword x1, potion x1
> say Hello?
The Lantern Inn is back at the North Gate. Go there to talk to the regulars.
```

That was `qwen3:8b`, the model recommended in week 10. Your game will be worded differently, and the regulars may hand off in other places. Talking isn't a turn: your HP, gold and turn number stay as they were.

## The big idea: a cast, as a subgraph

Week 11 made Grafholt one small graph, with a part for each job. Today adds a third part, `talk`, and the part is a whole multi-agent system:

```mermaid
graph TD
    START([START]) -->|starts with say| talk
    START -->|ends with ?| ask_rules
    START -->|anything else| play_turn
    talk --> END([END])
    ask_rules --> END
    play_turn --> END
```

Inside `talk`, the cast is a graph of its own, using every day of this week:

```mermaid
graph TD
    START([START]) --> director
    director -.-> marta
    director -.-> brin
    director -.-> wren
    marta <-.-> brin
    brin <-.-> wren
    wren <-.-> marta
    marta --> END([END])
    brin --> END
    wren --> END
```

| Part | What it is | Day |
|---|---|---|
| `director` | a supervisor: chooses who answers what you said | 1 |
| `marta`, `brin`, `wren` | agents, each with a goal, and handoff tools to the other two | 2 |
| the conversation | kept for each save slot, so the regulars remember what you said | 3 |
| `talk` | the node that translates: your words in, only what the regulars said out | 4 |

The three regulars:

- **Marta**, the innkeeper, wants every hero to set out fed, rested and cheerful.
- **Brin**, a guard of the North Gate, off duty, wants no hero sent to their death. He knows the road and its dangers.
- **Wren**, a travelling bard, wants a tale worth a song. She knows the old legends.

Each agent's prompt says what they want, what they know, and who to hand off to when someone else would answer better. That's all it takes to give an agent a personality.

The director uses day 1's supervisor with two differences. It returns a `Command(goto=speaker)` instead of a router, as in week 3, and adds nothing to the conversation. And when you start with a regular's name, like "Wren, sing for me!", `spoken_to()` picks them in code, with no model call. A model can get that wrong, and code can't, so there's no reason to pay for it.

The conversation is kept with `compile(checkpointer=True)`, from week 11's day 3: the cast keeps its own state in the game's saves, so each save slot has its own inn. Unlike day 3's swarm, no `active` key is needed. The director chooses again every time you speak, because at an inn you might turn to anyone.

## Where the code goes

Your code goes in a new file, **`grafholt/cast.py`**, at the top of the repo. It's already there, with the prompts and a few helpers done for you. You write the parts marked Step 1 to Step 4. Each one's instructions are in its docstring. Then step 4 adds three lines to your **`grafholt/world.py`**, from week 11.

`cast.py` imports `memory.py` and `saves.py`, as world.py does, and never imports `world.py`: the parts never import the parent.

## Step 1: handing off

Write `make_handoff()`, day 2's handoff tool, with the cap. Its runtime is `ToolRuntime[Context]`, with the game's context, as in week 5.

```bash
uv run pytest -k step1
```

## Step 2: the director

Write `make_director()`, a supervisor with structured output that returns a `Command`. If the model's reply doesn't fit, it falls back to Marta: it's her inn.

```bash
uv run pytest -k step2
```

## Step 3: the cast

Write `build_cast()`. A loop over `CAST` makes each regular's agent, with handoff tools to the other two, and adds it as a node with `destinations=`. Compile with `checkpointer=True`.

```bash
uv run pytest -k step3
```

## Step 4: talking, from the game

Write `is_talk()` and the `talk` node in `cast.py`. `talk` is day 4's translating node: only your words go in, and only what the regulars said comes out. Their tool calls and handoffs stay inside the cast. `scene()` is done for you.

Then **open your `grafholt/world.py`**, and join `talk` to the main graph:

1. Import it: `from grafholt import cast, memory, rules`.
2. In `route_input()`, return `'talk'` when `cast.is_talk(state['action'])`. Check it first, before the question mark, because you might say something that ends with one. Add `'talk'` to the `Literal` in its return type.
3. In `build_graph()`, add the node, `builder.add_node(cast.talk)`, and an edge from `'talk'` to `END`.

`play()` needs no change: `talk` returns a `reply`, like the other parts.

```bash
uv run pytest -k step4
```

When every test passes:

```bash
uv run pytest
```

## Play it

The game's `__main__.py` needs this week's version, which tells you how to talk to the regulars. Copy it over yours, from this day's folder:

```bash
cp solutions/grafholt/__main__.py ../../grafholt/__main__.py
```

Then from the top of the repo:

```bash
cd ../..
uv run -m grafholt
```

At the North Gate, say hello. Ask Brin about the road, or tell Wren about your hero. Then come back later, and see who remembers what.

Without a model in `.env`, the game plays week 3's plain commands, and the regulars only nod.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **A fourth regular.** Add someone to `CAST`, with a goal of their own, and give the director a fourth choice. Every regular gets a handoff to them from the loop in `build_cast()`.
2. **A long night.** The inn's conversation grows with everything you say. Keep only the newest messages when the cast is called, or summarise the oldest, as week 8 did with the story.
3. **Who's talking?** Stream from inside `talk` in `play()`, as week 11 did for the rules expert, and print a line when the director chooses someone, or when a regular hands off.

## This week you learned

1. A team of agents costs more than one agent. Use one when the jobs need different tools or instructions, or should be kept apart.
2. A supervisor is a node that chooses who acts next, with structured output, a fallback, and a cap on rounds.
3. A handoff tool returns `Command(goto=..., graph=Command.PARENT)`, carrying the agent's tool call and its answer to the next agent. Cap the handoffs.
4. Swarm style keeps a conversation going with whoever is active, with an `active` key and a checkpointer.
5. A team is a subgraph with its own state. A brief goes in and a report comes out, so each agent sees only what it needs.

**Next week:** parallel work. The game's nightly report reads every play session at once, with `Send` and map-reduce.
