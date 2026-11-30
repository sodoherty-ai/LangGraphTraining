# Day 5 capstone: the narrator

**Today:** Lanternfell learns to understand what the player types, and a narrator tells the story.
**Time:** about 1 hour.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week04_adding_an_llm/day5_capstone
```

Until now, the player had to type exact commands like `go n e`. This week a model reads whatever they type, and another call turns the game's dry log into a story. When you're done, you can play something like this (your narrator's words will differ):

```
You are at the North Gate. Ways out: north.
HP 24 | Gold 34 | sword x1, potion x1
> let's head into the woods and then go east
Mist parts as you step beneath the whispering trees, then turn east to where
the Old Ruins slump in the fog. Among the fallen stones, something glints: a
rusty key, cold in your hand.
```

This capstone is shorter than last week's. It's four steps, and most of the game is already built.

## The big idea: the model understands, the game decides

It would be easy to hand the whole game to the model: "you're a dungeon master, here's what the player said, tell them what happens". It would also be a mess. The model would forget the map, unlock doors without keys, and hand out gold that doesn't exist.

So the model gets two jobs, and only two:

1. **Understand.** Turn "let's head into the woods and then go east" into an `Action`, with the verb `go` and the target `north east`.
2. **Narrate.** Turn the game's log lines into a few vivid sentences.

Everything in between, where the hero is, what's locked, what the trap costs, stays in last week's `explore.py`, exactly as you wrote it. This is the third kind of failure from day 4, solved by design. The model can't open a locked door, because it never gets to decide.

## Where the code goes

Your code goes in a new file, **`lanternfell/narrator.py`**, at the top of the repo. It's already there, with the prompts, the state, the `play` node, the `take_turn()` function, and an empty function for each step.

It **reuses** last week's `explore.py` as it is. The `play` node calls your week 3 `take_turn()` to play the turn. So last week's capstone needs to pass its tests first.

It also uses `get_model()` from `lanternfell/llm.py`, which you met on day 1.

## The graph you're building

```mermaid
graph TD
    START([START]) --> understand
    understand -->|command, like 'go north east'| play
    play -->|the log lines this turn added| narrate
    narrate --> END([END])
```

The state holds the `explorer` (last week's whole game, as one value), what the player typed (`text`), the `command` for `explore.py`, this turn's `events`, and the `narration` the player sees. The model goes in the `Context`, as all week.

## Step 1: Action

The shape of what the player wants. Write two fields: `verb`, a `Literal` of the five game verbs plus `'unknown'`, and `target`, a string that defaults to `''`. Give each a `Field(description=...)`. Remember the descriptions are part of the prompt, so tell the model what goes in the target for each verb.

```bash
uv run pytest -k step1
```

## Step 2: understand

Ask the model for an `Action`, and turn it into the command string `explore.py` already understands, like `'go north east'` or `'rest'`. The system prompt tells the model which room the player is in and the ways out, so "the path to the trees" can become `north`.

Use `include_raw=True` from day 4. If the reply can't be read, the command is `'unknown'`. `explore.py` doesn't know that verb, so it replies "You don't know how to do that", and the game carries on.

```bash
uv run pytest -k step2
```

## Step 3: narrate

Send the `NARRATOR_STYLE` system prompt, then the room and this turn's events, and keep the reply as the narration. Read `NARRATOR_STYLE` at the top of the file. Telling the model what **not** to do ("never invent exits, items, people or results") matters as much as telling it what to do.

```bash
uv run pytest -k step3
```

## Step 4: build_graph

A straight line: `understand`, `play`, `narrate`. Add `context_schema=Context`, and give the two nodes that call the model a `RetryPolicy`, as on day 4.

```bash
uv run pytest -k step4
```

The step 4 tests play whole turns with a fake model. One of them asks the model to smash through the locked crypt door. Check what happens.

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

If `.env` isn't set up, the game tells you, and runs without the narrator, using last week's plain commands.

Try talking to it in different ways. Try something it can't do, like "fly to the tower". Try heading east from the crypt without the key, however politely you ask.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **A voice for the narrator.** Change `NARRATOR_STYLE` to a pirate, a nervous bard, or a weather forecaster. Same game, new story. That's the power of a prompt.
2. **Shorter turns.** If you're paying per token, narration on every turn adds up. Skip the `narrate` call when the only event is "You don't know how to do that", and show that line as it is.
3. **Remember the last turn.** The narrator only sees this turn. Pass last turn's narration into the prompt too, so it can say things like "back again".

## This week you learned

1. An LLM call sends messages and gets a message back. Keys go in `.env`, and `get_model()` hides the provider.
2. A node gets the model from the context, so tests can pass in a fake.
3. Structured output turns messy words into objects your code can trust, and lets a model make decisions a router acts on.
4. Retry failed calls, fall back on bad replies, and keep the facts in your own code.

**Next week:** tools. Instead of you deciding when to call the game, the model chooses which of your functions to call, in a loop. Lanternfell gets a game master.
