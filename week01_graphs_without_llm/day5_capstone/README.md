# Day 5 capstone: create your hero

**Today:** you start building **Lanternfell**, the text adventure you'll grow for the rest of the course.
**Time:** about 90 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week01_graphs_without_llm/day5_capstone
```

Every adventure needs a hero. Today you'll build the hero creator: you give it a name and a class, and it rolls your stats, works out your health and gold, gives you a title, and prints your character sheet. When you're done, you can play it:

```
$ uv run -m lanternfell
Welcome to Lanternfell.

What is your name, traveller? Ada
Choose your path (warrior, mage, rogue): mage

=== Ada the Clever ===
Class:    Mage
Strength: 8
Agility:  11
Wits:     17
HP:       18
Gold:     44

Keep this hero? (y/n)
```

It's a five-step pipeline. You'll use everything from this week: state, nodes, the five rules, `add_sequence`, and the tests.

## Where the code goes

Your code goes in **`lanternfell/character.py`** at the top of the repo, not in this day's folder. The file is already there with the state, some useful constants, and an empty function for each step. Each function's docstring has a short version of its step, so you can work in the file and only come back here for the details. The game itself, `lanternfell/__main__.py`, is already written. You don't need to touch it.

Lanternfell lives at the top of the repo because it isn't a one-day exercise. It's *your* project, and you'll keep adding to it every week. This day's folder only holds the tests that check it, and a reference solution.

## The graph you're building

```mermaid
graph LR
    START([START]) --> roll_stats --> apply_class_bonus --> work_out_hp_and_gold --> choose_title --> write_sheet --> END([END])
```

## The state

Already in the file for you:

```python
class HeroState(TypedDict, total=False):
    # Supplied by the caller
    name: str
    hero_class: HeroClass        # 'warrior', 'mage' or 'rogue'
    seed: int
    # Filled in by the nodes
    stats: dict[str, int]        # {'strength': ..., 'agility': ..., 'wits': ...}
    hp: int
    gold: int
    title: str
    sheet: str
```

`HeroClass` is defined near the top of the file as `Literal['warrior', 'mage', 'rogue']`. `Literal` is a type hint that means "only one of these exact values". Python doesn't enforce it when the code runs, but your editor will warn you if you pass something else, like `'wizard'`.

**What's a seed?** Your stats are rolled with dice, so they're random. But random results are impossible to test. A **seed** fixes that: if you create a random number generator with `random.Random(seed)`, it produces the same "random" numbers every time for the same seed. So the game can pass a different seed each time to get new heroes, and the tests can pass a fixed seed to get results they can check.

## Work through it one step at a time

**Open `lanternfell/character.py` in your editor now** (it's in the `lanternfell` folder at the top of the repo). You'll fill in one function per step, from top to bottom.

Each step has its own tests. Do a step, run its tests, and only move on when they pass.

### Step 1: roll_stats

Roll three stats in this order: `strength`, then `agility`, then `wits`. Each one is the total of three six-sided dice.

```python
dice = random.Random(state['seed'])
dice.randint(1, 6)          # one dice roll, from 1 to 6
```

Make one `dice` at the start of the node and use it for all nine rolls. Return `{'stats': {'strength': ..., 'agility': ..., 'wits': ...}}`.

The constant `STAT_NAMES` at the top of the file lists the stats in the right order, so you can loop over it.

```bash
uv run pytest -k step1
```

### Step 2: apply_class_bonus

Each class is good at one thing. Add **2** to one stat:

| Class | Stat that gets +2 |
|---|---|
| warrior | strength |
| rogue | agility |
| mage | wits |

This mapping is already in the file as `CLASS_BONUS`.

Return the new stats as `{'stats': {...}}`. Day 2's rule 2 applies here: your new dict **replaces** the old one, so it needs all three stats, not just the one you changed.

One trap: don't change `state['stats']` in place. Make a copy first with `dict(state['stats'])`, change the copy, and return that. The tests check you didn't touch the original.

```bash
uv run pytest -k step2
```

### Step 3: work_out_hp_and_gold

Use the stats (which now include the bonus) to work out:

- **hp** = 10 + strength. Warriors are tough, so they get an extra 5.
- **gold** = 10 + 2 × wits.

Return both in one dict: `{'hp': ..., 'gold': ...}`.

```bash
uv run pytest -k step3
```

### Step 4: choose_title

Your title comes from your best stat:

| Best stat | Title |
|---|---|
| strength | the Strong |
| agility | the Swift |
| wits | the Clever |

If two or more stats tie for best, the first one in `STAT_NAMES` order wins (strength, then agility, then wits). `TITLES` in the file has the mapping.

<details>
<summary>Hint</summary>

`max(STAT_NAMES, key=lambda stat: stats[stat])` gives you the name of the best stat. When there's a tie, `max` returns the first one it saw, which is exactly the rule you need.
</details>

```bash
uv run pytest -k step4
```

### Step 5: write_sheet

Build the character sheet as one string, with lines joined by `'\n'`. It must look exactly like this (note the lining up of the numbers, and that the class starts with a capital letter):

```
=== Ada the Clever ===
Class:    Mage
Strength: 8
Agility:  11
Wits:     17
HP:       18
Gold:     44
```

Return `{'sheet': ...}`. No newline at the end.

The lining up comes from the labels themselves: each one is padded with spaces to the same width, like `'Class:    '` and `'Agility:  '`. For the capital letter, `'mage'.capitalize()` gives `'Mage'`.

```bash
uv run pytest -k step5
```

If this fails, look closely at the `E` lines. They show your sheet and the expected one side by side, and it's usually a space.

### Step 6: build_graph

Wire the five nodes into the pipeline shown at the top, and return the compiled graph. The node names must match the function names exactly. (If you use `add_sequence`, they will.)

```bash
uv run pytest -k step6
```

### Step 7: create_hero

This is the function the game calls. It takes a name, a class and an optional seed, runs the graph, and returns the final state.

1. If `seed` is `None`, pick a random one: `random.randrange(1_000_000)`.
2. Call `invoke()` on the graph with `name`, `hero_class` and `seed`.
3. Return the result.

Get the graph by calling `build_graph()` inside `create_hero`. Building a graph this small is quick, so doing it each time a hero is created is fine.

```bash
uv run pytest -k step7
```

## Play it

When all seven steps pass, run all the capstone's tests together:

```bash
uv run pytest
```

The last line should say `21 passed`.

Then play:

```bash
uv run -m lanternfell
```

Roll a few heroes. Try each class.

## Stretch goals (no tests)

1. **Watch it build.** Add a `--debug` flag to `__main__.py` that streams the graph with `stream_mode='updates'` and prints what each node decided. (`'--debug' in sys.argv` tells you whether the flag was given, after `import sys`.)
2. **Draw it.** Save your graph's Mermaid diagram to `lanternfell/GRAPH.md`.
3. **Lucky heroes.** Add a sixth node, `lucky_find`, between `work_out_hp_and_gold` and `choose_title`. If any stat is 18, the hero finds 50 extra gold. Step 6's test will now fail, because it checks the graph's exact shape. That's expected for a stretch goal.

## Stuck?

The reference version is in `solutions/lanternfell/character.py` in this day's folder. Try each step properly first. If you're stuck on one step, look at only that function, close it, and write your own.

## Quiz: the whole week

Six questions on the week, including the hero creator. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

Pick an answer and it tells you straight away whether you were right, and why.

## Week 1 done

You can now build graphs, predict what they do, debug them, and draw them, and you have the start of a game.

**Next week:** state in depth. You'll learn **reducers**, which fix the "replace instead of add" problem for good, and Lanternfell gets an inventory and an adventure log.
