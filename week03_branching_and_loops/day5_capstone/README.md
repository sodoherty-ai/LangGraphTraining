# Day 5 capstone: explore the map

**Today:** your hero sets off across a map, with a locked door, a trap, and a maze to get lost in.
**Time:** about 2 hours.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week03_branching_and_loops/day5_capstone
```

Last week every turn ran every node, in a straight line. This week the turn graph **branches** to the right action, and a new `go` action **loops**, walking the hero from room to room. When you're done, you can play this:

```
You are at the North Gate. Ways out: north.
HP 24 | Gold 34 | sword x1, potion x1
> go n e
You go north to the Whispering Wood.
You go east to the Old Ruins.
You find a rusty key.

You are at the Old Ruins. Ways out: west, north.
HP 24 | Gold 34 | sword x1, potion x1, rusty key x1
> go n
You go north to the Crypt.
A trap! You lose 6 HP.
```

You'll use everything from this week: routers with `Literal` hints, loops, `Command`, and the recursion limit.

## Where the code goes

Your code goes in a new file, **`lanternfell/explore.py`**, at the top of the repo, next to last week's files. It's already there, with the map, the state, four finished nodes and an empty function for each step.

`explore.py` **reuses** last week's work: it imports `buy`, `search`, `use_item`, `rest`, `end_turn` and the state classes from your `lanternfell/adventure.py`. So your week 2 capstone needs to pass its tests before this one can. Reusing code like this, instead of copying it, is how a real project grows.

## The map

```mermaid
graph LR
    gate[North Gate] ---|north / south| wood[Whispering Wood]
    wood ---|east / west| ruins[Old Ruins<br>a rusty key]
    ruins ---|north / south| crypt[Crypt<br>a trap: -6 HP]
    crypt -->|east, locked: needs the rusty key| tower[Watchtower<br>the way home]
    wood ---|north / south| maze[Hedge Maze]
    maze -.->|if you find the way| tower
```

It's all in the `MAP` constant at the top of `explore.py`. Each room has a `'name'` and its `'exits'` (a dict from direction to room), and some have an `'item'`, a `'trap'` (the HP it costs) or `'locked'` exits (a dict from direction to the item that opens it).

There are two ways to the Watchtower. The safe way: fetch the key from the ruins, survive the crypt's trap, and unlock the door. The quick way: go into the maze and hope. Wander too long, and the recursion limit catches you, and you're lost.

## The graph you're building

```mermaid
graph TD
    START([START]) --> read_action
    read_action -.-> buy & search & use_item & rest & not_understood & start_walk
    buy & search & use_item & rest & not_understood --> end_turn
    start_walk --> walk
    walk -.-> enter_room
    walk -.-> end_turn
    enter_room -.-> walk & wander & escape & fall
    wander -.-> wander
    wander -.-> enter_room
    escape & fall --> end_turn
    end_turn --> END([END])
```

Dotted lines are decided while the graph runs. Here's how each choice is made:

- **After `read_action`**, a router, `route_action`, picks the action node. This fixes last week's clumsy straight line. Only the right node runs now. (Last week's action nodes still check the verb, which does no harm.)
- **`walk`** returns a `Command`. It takes the next direction off the route and either moves the hero and goes to `enter_room`, or stops the walk at `end_turn`. Choosing and updating belong together here, so it's a `Command`.
- **After `enter_room`**, a router, `route_after_room`, decides what happens next: the hero has died, escaped, wandered into the maze, or carries on walking. It only reads the state, so it's a router.
- **`wander`** returns a `Command` that loops back to itself until the hero finds the way out of the maze.

The loop is `walk -> enter_room -> walk -> ...`, once for each step of the route. Inside the maze, there's a second loop, `wander -> wander -> ...`, that only the recursion limit can stop if the dice are against you.

## The state

```python
class Explorer(Adventurer):          # the OUTPUT schema: last week's keys, plus...
    room: str                        # where the hero is, a key of MAP
    status: str                      # 'exploring', 'escaped' or 'dead'
    found: list[str]                 # rooms whose item has been picked up


class ExplorerInput(Explorer):       # the INPUT schema
    action: str


class ExploreState(TurnState, total=False):   # the OVERALL state: last week's, plus...
    room: str
    status: str
    found: Annotated[list[str], operator.add]
    route: list[str]                 # the directions still to walk this turn
    wander_steps: int                # steps taken in the maze this turn
```

As last week, the game keeps the `Explorer` between turns and passes it back in with each action.

## Work through it one step at a time

**Open `lanternfell/explore.py` in your editor now.** You'll fill in one function per step, from top to bottom. Do a step, run its tests, and only move on when they pass.

### Step 1: route_action

The router after `read_action`. Return the node for the verb: `'buy'`, `'search'` and `'rest'` go to nodes with the same name, `'use'` goes to `'use_item'`, `'go'` goes to `'start_walk'`, and anything else goes to `'not_understood'`.

The `Literal` return type is already written for you. Look at how it lists every node the router can return.

```bash
uv run pytest -k step1
```

### Step 2: start_walk

Turn the target into the route. `'go n east e'` has the target `'n east e'`, which becomes `['north', 'east', 'east']`. `DIRECTIONS` maps each short form to its full name. `DIRECTIONS.get(word, word)` gives the full name, or the word itself if it isn't a short form.

Return `{'route': [...], 'wander_steps': 0}`. If the route is empty, add the log line `'Go where? Try go north, or go n e.'` too.

```bash
uv run pytest -k step2
```

### Step 3: walk

The heart of the loop. `walk` returns a `Command` every time.

1. If the route is empty, the walk is over: `Command(goto='end_turn')`.
2. Otherwise take the first direction. `here = MAP[state['room']]` is the room the hero is in.
3. If `here['exits']` has no such direction: log `"You can't go west from here."`, clear the route, and go to `'end_turn'`.
4. If the direction is locked (`here.get('locked', {}).get(direction)` gives the item needed, or `None`) and the hero has none of that item: log `'The way east is locked. You need a rusty key.'`, clear the route, and go to `'end_turn'`.
5. Otherwise: set `room` to the room that direction leads to, set `route` to the **rest** of the route, log `'You go north to the Whispering Wood.'` (using the new room's `'name'`), and go to `'enter_room'`.

`route` has no reducer, so you return the new list, `route[1:]`. `log` has one, so you return only the new line.

```bash
uv run pytest -k step3
```

### Step 4: enter_room

What happens on arrival. A room can have a trap, an item, both, or neither:

- **A trap:** take `room['trap']` off `hp`, and log `'A trap! You lose 6 HP.'`. `hp` has no reducer, so return the new value.
- **An item**, if this room isn't in `state['found']` yet: add one of it to the inventory, add the room's key (like `'ruins'`) to `found`, and log `'You find a rusty key.'`. Both `inventory` and `found` have reducers, so return only the changes.

If neither happens, return `{}`.

```bash
uv run pytest -k step4
```

### Step 5: route_after_room

The router after `enter_room`. The order of the checks matters: a hero who dies on arrival at the Watchtower has still died.

| Check, in this order | Return |
|---|---|
| `hp` is 0 or less | `'fall'` |
| the room is `EXIT_ROOM` | `'escape'` |
| the room is `MAZE_ROOM` | `'wander'` |
| otherwise | `'walk'` |

`escape` and `fall` are already written. Look at them to see what they do.

```bash
uv run pytest -k step5
```

### Step 6: wander

One step lost in the maze, as a `Command` that loops back to itself. Roll a ten-sided die, seeded from the turn and the step, so the tests can predict it:

```python
dice = random.Random(state['turn'] * 1000 + state['wander_steps'])
```

On a roll of 1 (`dice.randint(1, 10) == 1`), the hero finds the way: set `room` to `EXIT_ROOM`, clear the route, log `'You find a way through the maze!'`, and go to `'enter_room'`, which will lead to `escape`. Otherwise add 1 to `wander_steps` and go to `'wander'` again, with nothing in the log.

```bash
uv run pytest -k step6
```

### Step 7: build_graph

Wire it all together, with `ExploreState`, and `ExplorerInput` and `Explorer` as the schemas. The docstring lists every node and edge. Three things to remember from this week:

- `add_conditional_edges('read_action', route_action)` and `add_conditional_edges('enter_room', route_after_room)` for the two routers.
- **No edges at all** out of `walk` or `wander`. Their `Command`s decide.
- Every action node, and `escape` and `fall`, goes to `end_turn`.

There are 13 nodes, so a `for node in [...]` loop over them with `builder.add_node(node)` saves some typing.

```bash
uv run pytest -k step7
```

If a test fails, draw your graph and compare it with the picture above, or stream it to see the path it took, as on day 4.

### Step 8: start_exploring and take_turn

`start_exploring(adventurer)` adds three keys to last week's adventurer: `room` is `START_ROOM`, `status` is `'exploring'`, and `found` is `[]`. `{**adventurer, 'room': ...}` builds it in one line.

`take_turn(explorer, action)` runs one turn with a recursion limit:

```python
build_graph().invoke({**explorer, 'action': action}, {'recursion_limit': RECURSION_LIMIT})
```

If that raises `GraphRecursionError`, the hero is lost in the maze. Return the explorer **as it was before the turn**, but with `LOST_LINE` added to the log and `turn` one higher. Like any exception, the error throws away everything the run did, so the whole turn is undone.

```bash
uv run pytest -k step8
```

## Play it

When all eight steps pass, run all the capstone's tests together:

```bash
uv run pytest
```

The last line should say `36 passed`.

The game needs the new `__main__.py`, which starts the hero at the North Gate and keeps going until you escape or fall. Copy it over yours, as last week:

```bash
cp solutions/lanternfell/__main__.py ../../lanternfell/__main__.py      # macOS and Linux
copy solutions\lanternfell\__main__.py ..\..\lanternfell\__main__.py    # Windows
```

Then play:

```bash
uv run -m lanternfell
```

Try both ways to the Watchtower. Remember you can still `buy`, `search`, `use` and `rest`, and a potion or two might help in the crypt.

## Stretch goals (no tests)

1. **Look around.** Add a `look` verb that logs the room's name and its ways out, without moving. You'll need a node, a line in the router, and an edge to `end_turn`.
2. **A second trap.** Add a room with a trap of its own, joined to the map. Only `MAP` needs to change. That's the payoff of keeping the map as data.
3. **A crueller maze.** Make each step in the maze cost 1 HP instead of being free, so wandering too long can kill you before the recursion limit does. Which check stops the loop first?

## Stuck?

The reference version is in `solutions/lanternfell/explore.py` in this day's folder. Try each step properly first. If you're stuck on one step, look at only that function, close it, and write your own.

## Quiz: the whole week

Six questions on the week, including the map. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Week 3 done

You can now make a graph choose its path, loop until a job is done, stop a loop that won't, and pick the right tool for each decision. Lanternfell has a map, a goal, and a way to lose.

**Next week:** you add an LLM. A narrator describes each room, and the player can type in plain English instead of exact commands. The map you built this week stays in charge of what's actually possible.
