# Day 3: Command

**Today:** `Command`, which lets a node change the state and choose the next node, in one return.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week03_branching_and_loops/day3_command
```

So far, changing the state and choosing where to go have been two separate jobs: a node changes the state, then a router reads it and picks the next node. Often that's exactly right. But sometimes the decision and the change belong together. "If you can pay the toll, take the coins **and** let you across." Splitting that into a node and a router means writing the same check twice. `Command` lets one node do both.

---

## Learn: a node that says where to go

Instead of a dict, a node can return a `Command` (from `langgraph.types`):

```python
return Command(update={'coins': state['coins'] - TOLL}, goto='cross')
```

- `update` is the state change. It's exactly what the node would have returned as a dict, and it goes through reducers in the same way.
- `goto` is the name of the next node, or `END`.

**Open `demos/toll_bridge.py` in your editor.** A troll guards a bridge. The `troll` node checks your coins, takes the toll and sends you across, or sends you back. The numbered comments in the file match these points:

1. `troll` returns a `Command` on both paths, each with its own update and its own `goto`.
2. The return type, `Command[Literal['cross', 'turn_back']]`, lists everywhere the node can go. It does the same job as a router's `Literal` hint: LangGraph uses it to draw the graph.
3. There are **no edges** out of `troll` in `build_graph()`. The `Command` decides where to go, so no normal or conditional edge is needed.

Run it:

```bash
uv run demos/toll_bridge.py
```

```
{'coins': 2, 'message': 'The troll takes 3 coins. You cross the bridge.'}
{'coins': 1, 'message': 'The troll laughs at your empty purse. You turn back.'}

__start__ -> troll
troll -> cross
troll -> turn_back
cross -> __end__
turn_back -> __end__
```

4. Two purses take two paths.
5. The edges listed at the end include both paths out of `troll`. That's the return type from point 2 at work. Without it, LangGraph can't see inside the function, so the drawing gets the paths out of `troll` wrong.

## Do: exercise 1, the castle gate

**Open `exercises/ex1_castle_gate.py`.** A guard checks a password, sets a message, and sends the visitor to the courtyard or the moat, all in one `Command`. Write `guard()` by following its docstring.

```bash
uv run pytest -k ex1
```

---

## Learn: two ways Command can surprise you

**Open `demos/command_gotchas.py` in your editor**, and run it:

```bash
uv run demos/command_gotchas.py
```

```
Section 1: {'visited': ['fork', 'left', 'right']}
Task fork with path ('__pregel_pull', 'fork') wrote to unknown channel branch:to:lfet, ignoring it.
Section 2: {'visited': ['fork']}
```

**Section 1: a Command doesn't replace normal edges.** The `fork` node returns a `Command` to go left. But the graph also has a normal edge from `fork` to `right`. Both run! A `Command`'s `goto` **adds** a path. It doesn't cancel the edges you drew. So when a node returns a `Command`, don't give it normal or conditional edges as well.

**Section 2: a typo in `goto` is only a warning.** Unlike a router, the `Literal` in a `Command`'s return type is only used for drawing. It isn't checked. A `goto` to a node that doesn't exist prints a warning, and the graph stops quietly. That's a good reason to test nodes that return a `Command`. A test can call the node directly and check where it says to go:

```python
command = guard({'password': 'swordfish'})
assert command.goto == 'courtyard'
```

Today's tests do exactly that. Open `tests/test_exercises.py` to see them.

### Loops with Command

A `Command` can send the graph back to the node that returned it, which makes a loop with no edges at all:

```python
def change_light(state) -> Command[Literal['change_light', '__end__']]:
    ...
    return Command(update=..., goto='change_light')
```

Yesterday's rules still apply. The node must make progress, something must decide when to stop, and you should set a recursion limit.

## Do: exercise 2, a traffic light

**Open `exercises/ex2_traffic_light.py`.** A traffic light changes colour a set number of times. One node does everything: it changes the colour, records it, and either goes round again or ends. Write `change_light()` by following its docstring.

```bash
uv run pytest -k ex2
uv run exercises/ex2_traffic_light.py
```

---

## Quiz: check what stuck

Six quick questions on `Command`. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A node can return `Command(update=..., goto=...)` to change the state and choose the next node, in one return.
2. `update` works exactly like a node's normal dict, reducers included.
3. Give the node a `Command[Literal[...]]` return type, so the graph is drawn properly. Don't add edges out of it.
4. A `Command` adds a path. Any normal edges from the same node still run.
5. A typo in `goto` is only a warning, so test where your `Command` nodes say to go.

**Tomorrow:** how to choose between normal edges, routers and `Command`, and how to find out which way a graph really went.
