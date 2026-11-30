# Day 5 capstone: inventory and adventure log

**Today:** your hero leaves town. Lanternfell gets an inventory, a shop, an adventure log, and a graph that runs one turn of the game.
**Time:** about 90 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week02_state_in_depth/day5_capstone
```

Last week you built the hero creator. This week the hero gets to do something. When you're done, you can play it:

```
Ada the Clever sets out from Lanternfell.
The shop sells: torch (5 gold), rope (8 gold), potion (12 gold).
Type buy <item>, search, use <item> or rest. Type quit to stop.

HP 18 | Gold 44 | staff x1, potion x2
> buy torch
You buy a torch for 5 gold.

HP 18 | Gold 39 | staff x1, potion x2, torch x1
> search
You find a potion.

HP 18 | Gold 39 | staff x1, potion x3, torch x1
> use potion
You drink a potion. (+10 HP)
```

You'll use everything from this week: reducers from `operator`, a reducer you write yourself, and input and output schemas.

## Where the code goes

Your code goes in **`lanternfell/adventure.py`** at the top of the repo, next to last week's `character.py`. The file is already there, with the constants, the state classes, two finished nodes and an empty function for each step. Each function's docstring has a short version of its step.

You need a working `character.py` from week 1 to play the game at the end, but not for the tests.

## How a turn works

Each time the player types something, the game calls `take_turn()`, which runs this graph **once**:

```mermaid
graph LR
    START([START]) --> read_action --> buy --> search --> use_item --> rest --> end_turn --> END([END])
```

`read_action` splits what the player typed into a **verb** (`buy`) and a **target** (`potion`). Then every action node runs, one after the other. Each one checks the verb first, and if the action isn't for it, returns `{}`: week 1's rule 4, "no change". So when the player types `buy potion`, only `buy` changes anything. `end_turn` adds one to the turn counter.

Running every node and having most of them do nothing is a bit clumsy. Next week you'll learn **conditional edges**, which send the graph straight to the right node instead.

## The state

There are three state classes in the file, just like day 4:

```python
class Adventurer(TypedDict):          # the OUTPUT schema
    hp: int
    gold: int
    inventory: dict[str, int]          # item name -> how many, like {'potion': 2}
    log: list[str]                     # everything that has happened, one line each
    turn: int


class TurnInput(Adventurer):          # the INPUT schema
    action: str                        # what the player typed


class TurnState(TypedDict, total=False):   # the OVERALL state
    action: str
    verb: str
    target: str
    hp: int
    gold: int
    inventory: dict[str, int]
    log: list[str]
    turn: int
```

`class TurnInput(Adventurer)` means "everything in `Adventurer`, plus `action`". A `TypedDict` can build on another one like this.

**The graph doesn't remember anything between turns yet.** So the game keeps the `Adventurer` itself, passes it in with each action, and gets the new `Adventurer` back. Remember from day 1 that the input goes through the reducers: the inventory and log the game passes in are added to empty starting values, so they arrive unchanged. In week 6 you'll make the graph remember between turns by itself.

`verb` and `target` are working-out, like the travel quote's `distance` on day 4. They're in the overall state, but not in either schema, so a caller never sees them.

## Work through it one step at a time

**Open `lanternfell/adventure.py` in your editor now** (it's in the `lanternfell` folder at the top of the repo). You'll fill in one function per step, from top to bottom. Do a step, run its tests, and only move on when they pass.

### Step 1: merge_counts

The inventory is a dict of counts, like `{'potion': 2, 'staff': 1}`. Write its reducer. The update is a dict of **changes**: `{'potion': 1}` adds a potion, and `{'potion': -1}` takes one away. Any item whose count ends up at 0 or less is left out, so the bag never shows `potion x0`.

```python
merge_counts({'potion': 2, 'rope': 1}, {'potion': -1, 'torch': 1})
# {'potion': 1, 'rope': 1, 'torch': 1}
```

This is day 2's exercise 2 again, with numbers. Remember day 2's three rules: take `(current, update)`, return a new dict without changing either one, and make it work from empty.

<details>
<summary>Hint</summary>

Copy `current` with `dict(current)`. Loop over `update.items()` and add each change with `counts.get(item, 0) + change`. Then build the result with only the items whose count is more than 0. A dict comprehension does that in one line: `{item: count for item, count in counts.items() if count > 0}`.
</details>

```bash
uv run pytest -k step1
```

### Step 2: the reducers

Give four keys in `TurnState` their reducers, using `Annotated` as on day 1:

| Key | Reducer | Why |
|---|---|---|
| `gold` | `operator.add` | nodes return the gold gained (`10`) or spent (`-12`) |
| `inventory` | `merge_counts` | nodes return the change, like `{'potion': -1}` |
| `log` | `operator.add` | nodes return only their new lines |
| `turn` | `operator.add` | `end_turn` returns `1` |

Leave `hp` without a reducer, so nodes return the **new** hp. That way you'll have both kinds side by side, and you'll need to remember which is which in step 6.

`merge_counts` is defined above `TurnState` in the file, so you can use it there.

```bash
uv run pytest -k step2
```

### Step 3: read_action

Lowercase the action and split it into words with `.split()`. With no arguments, `.split()` splits on any run of spaces and ignores spaces at the ends, so `'  Buy  Potion '` becomes `['buy', 'potion']`.

The first word is the verb. The rest, joined with single spaces, is the target. So `'use rusty key'` gives the verb `'use'` and the target `'rusty key'`. If there are no words at all, the verb and the target are both `''`.

If the verb isn't one of `VERBS`, add this line to the log too:

```
You don't know how to do that. Try buy, search, use or rest.
```

Return `{'verb': ..., 'target': ...}`, and add a `'log'` key only when the verb is unknown.

```bash
uv run pytest -k step3
```

### Step 4: buy

Look at `rest()` further down the file first. It's finished, and it shows the shape of every action node: check the verb, return `{}` if it's not yours, otherwise return the changes.

`buy` buys one of the target from `SHOP`, which maps each item to its price. There are three outcomes:

| What happens | Return |
|---|---|
| The shop doesn't sell it | `{'log': ['The shop has no dragon.']}` |
| Not enough gold | `{'log': ['You need 8 gold for a rope.']}` |
| It works | `{'gold': -8, 'inventory': {'rope': 1}, 'log': ['You buy a rope for 8 gold.']}` |

Having exactly the price is enough. Thanks to the reducers, a purchase returns only **changes**. Don't work out the new gold or the new inventory yourself, or you'll hit day 1's doubling trap.

```bash
uv run pytest -k step4
```

### Step 5: search

Searching finds something different each turn. What you find is `FINDS[state['turn'] % len(FINDS)]`. The `%` makes the list wrap around: on turn 6 you're back to the start.

| Found | Return |
|---|---|
| `'gold'` | `{'gold': 10, 'log': ['You find 10 gold.']}` |
| `'nothing'` | `{'log': ['You find nothing.']}` |
| any item | `{'inventory': {'rope': 1}, 'log': ['You find a rope.']}` |

```bash
uv run pytest -k step5
```

### Step 6: use_item

| What happens | Return |
|---|---|
| The hero has none of the target | `{'log': ['You have no sword.']}` |
| The target is `'potion'` | the new hp (`state['hp'] + POTION_HP`), one potion taken away, and the log line `'You drink a potion. (+10 HP)'` |
| Anything else | `{'log': ['You wave the staff around. Nothing happens.']}` and the item stays in the bag |

Watch out for the mix here. `hp` has no reducer, so you return the **new value**. `inventory` has a reducer, so you return the **change**, `{'potion': -1}`. Use `state['inventory'].get(target, 0)` to find out how many the hero has without a `KeyError`.

```bash
uv run pytest -k step6
```

### Step 7: build_graph

Wire the six nodes in the order shown at the top, and pass both schemas, as on day 4:

```python
StateGraph(TurnState, input_schema=TurnInput, output_schema=Adventurer)
```

```bash
uv run pytest -k step7
```

### Step 8: start_adventure and take_turn

Two small functions that the game calls.

`start_adventure(hero)` takes a hero from last week's `create_hero()` and returns the starting `Adventurer`:

- `hp` and `gold` come from the hero.
- `inventory` is a **copy** of the `STARTING_KIT` for the hero's class. Use `dict(...)` to copy it, or the first potion you drink is taken out of `STARTING_KIT` itself.
- `log` starts with one line: `'Ada the Clever sets out from Lanternfell.'`, using the hero's name and title.
- `turn` starts at 0.

`take_turn(adventurer, action)` runs one turn. Invoke the graph with everything in the adventurer, plus the action. `{**adventurer, 'action': action}` builds that dict. Return the result.

```bash
uv run pytest -k step8
```

## Play it

When all eight steps pass, run all the capstone's tests together:

```bash
uv run pytest
```

The last line should say `37 passed`.

The game itself, `lanternfell/__main__.py`, needs one change to start the adventure after you've made your hero. The new version is in this day's `solutions/` folder. Copy it over yours:

```bash
cp solutions/lanternfell/__main__.py ../../lanternfell/__main__.py      # macOS and Linux
copy solutions\lanternfell\__main__.py ..\..\lanternfell\__main__.py    # Windows
```

Then play:

```bash
uv run -m lanternfell
```

Buy things, search a few times, and drink your potions. Type `quit` to stop.

## Stretch goals (no tests)

1. **Sell things.** Add a `sell` verb and a `sell` node that gives back half the price of an item from `SHOP`. Add it to `VERBS` and to the graph. Step 7's test checks the graph's exact shape, so it will fail. That's expected for a stretch goal.
2. **Show the inventory.** Add a `look` verb that logs one line listing everything in the bag. It changes nothing else.
3. **Keep the log short.** The log grows every turn. Change `log`'s reducer to one you write, which keeps only the last 20 lines.

## Stuck?

The reference version is in `solutions/lanternfell/adventure.py` in this day's folder. Try each step properly first. If you're stuck on one step, look at only that function, close it, and write your own.

## Quiz: the whole week

Six questions on the week, including the adventure turn. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Week 2 done

You can now control exactly how updates combine, write your own reducers, choose the right kind of state class, and give a graph a clean public face. Lanternfell has an inventory, a shop and an adventure log.

**Next week:** branching and loops. Instead of running every node and ignoring most of them, the graph will choose where to go next, and the hero gets a map to explore.
