# Day 2: Loops

**Today:** edges that point backwards, which make a graph loop, and the safety net that stops a loop that never ends.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week03_branching_and_loops/day2_loops
```

Yesterday a router chose between branches that all went forwards. But nothing says the router has to send the graph forwards. If it sends it back to an earlier node, or to the same node again, the graph **loops**. This is how agents work: think, act, look at the result, and go round again until the job is done. You'll build exactly that loop in week 5.

---

## Learn: a loop is a router that can point back

**Open `demos/guessing_game.py` in your editor.** The graph guesses a secret number from 1 to 100. Each time round, it guesses the middle of the numbers that are left, and narrows them down. The numbered comments in the file match these points:

1. `guess` is the node that runs each time round the loop. It adds its guess to `guesses`, which has a reducer, and moves `low` or `high`.
2. `route_guess` is the router. If the last guess was right, it returns `END`. Otherwise it returns `'guess'`.
3. The conditional edge goes from `guess` back to `guess`. That's the whole loop. There's no special loop command in LangGraph: a loop is just a router that can send the graph back.

Run it:

```bash
uv run demos/guessing_game.py
```

```
Guesses: [50, 25, 37]
Step 1: {'guess': {'guesses': [50], 'low': 51}}
Step 2: {'guess': {'guesses': [75], 'low': 76}}
Step 3: {'guess': {'guesses': [88], 'low': 89}}
Step 4: {'guess': {'guesses': [94], 'high': 93}}
Step 5: {'guess': {'guesses': [91], 'high': 90}}
Step 6: {'guess': {'guesses': [89], 'low': 90}}
Step 7: {'guess': {'guesses': [90]}}
Saved the drawing to guessing_graph.md
```

4. It found 37 in three guesses.
5. Streaming, which you met in week 1, shows the loop going round. The same node runs seven times, with a different state each time.
6. Open the preview of `demos/guessing_graph.md`. The loop is the dotted line that leaves `guess` and comes straight back to it.

Every loop needs two things: a node that **makes progress** (here, narrowing down the numbers), and a router that **knows when to stop**. If either one is missing, the loop never ends.

## Do: exercise 1, countdown

**Open `exercises/ex1_countdown.py`.** A rocket counts down from a number, then launches. The `tick` node is done. Write the router, then add the conditional edge that makes the loop. The docstrings say what's needed.

```bash
uv run pytest -k ex1
uv run exercises/ex1_countdown.py
```

---

## Learn: loops that never end

**Open `demos/endless_loop.py` in your editor.** A kettle heats up by 15 degrees at a time, until it boils at 100. But the router checks for **exactly** 100, and starting from 20, the kettle goes 95, then 110. It never hits 100, so the router never returns `END`.

Run it:

```bash
uv run demos/endless_loop.py
```

```
Stopped: Recursion limit of 10 reached without hitting a stop condition. You can increase the limit by setting the `recursion_limit` config key.
From 25: {'temperature': 100}
```

The numbered comments match these points:

1. The bug is in `route_kettle`: `== 100` should be `>= 100`. This kind of bug is easy to write and hard to spot.
2. The **recursion limit** is LangGraph's safety net. It counts the steps the **whole run** takes, where each node that runs is one step. More on what counts as a step in a moment. When a run reaches the limit, LangGraph stops it and raises `GraphRecursionError`. You set the limit in the **config**, a dict passed as the second argument to `invoke()` (or `stream()`):

   ```python
   graph.invoke({'temperature': 20}, {'recursion_limit': 10})
   ```

3. A run that finishes in time doesn't notice the limit at all.

The name is a bit misleading, because nothing is really recursing. Think of it as a **step limit**.

**Always set your own limit on a graph that loops.** The default is very high (over ten thousand steps in this version of LangGraph), so a broken loop would keep going for a long time before it stopped. Pick a number comfortably above the most steps a good run could need. Later in the course, when every step calls an LLM, a runaway loop costs real money, so this matters even more.

When you hit the limit, you can catch the error like any other exception:

```python
from langgraph.errors import GraphRecursionError

try:
    result = graph.invoke(start, {'recursion_limit': 10})
except GraphRecursionError:
    ...  # give up politely
```

Sometimes hitting the limit is a bug, and sometimes it's a normal outcome, like "the search took too long, so give up". In this week's capstone, it's what happens when your hero gets lost in a maze.

## Learn: what counts as a step, and how to pick a limit

**Open `demos/step_budget.py` in your editor.** It has two small graphs: a washing machine that never finishes, and a robot vacuum that knows when to go home. Run it:

```bash
uv run demos/step_budget.py
```

```
Section 1: wash -> rinse -> spin -> wash -> rinse -> spin -> wash
Section 1: 7 steps in total, and wash ran 3 times
Section 2: {'rooms_cleaned': 4, 'status': 'docked after 4 rooms'}
Section 2: {'rooms_cleaned': 8, 'status': 'docked after 8 rooms'}
```

**Section 1: the limit counts the whole run.** The limit is 7, and the run stopped after 7 steps. But `wash` only ran 3 times. The limit doesn't count how often one node repeats. Every node that runs, anywhere in the graph, uses up one step from the same budget. (Later in the course you'll see nodes that run side by side in the same step. They count as one step together.)

**How big should the limit be?** LangGraph doesn't work it out for you. You count it yourself:

> steps before the loop + (steps in one lap of the loop x the most laps you expect) + steps after the loop

A run that finishes normally needs a limit **at least one higher** than the steps it takes, and then you add some headroom on top. For example, the guessing game has one step per lap, and never needs more than 7 laps for a number from 1 to 100. So 7 steps, and a limit of 10 or so is plenty.

**The better habit: let your own counter stop the loop.** Counting steps for the limit gets fiddly as graphs grow. So don't rely on the limit to end a loop. Keep a counter in the state, and let the router check it:

```python
MAX_LAPS = 5

def route_lap(state: RaceState) -> Literal['run_lap', 'finish']:
    if state['laps'] >= MAX_LAPS:
        return 'finish'
    return 'run_lap'
```

Now the loop ends where you decided, with a proper result, and the recursion limit is just a **safety net** in case your counter has a bug. You've already met this pattern in exercise 1, where the count goes down to zero, and you'll see it again with the riddle door on day 4.

**Section 2: `RemainingSteps`.** Sometimes a node needs to know how close the run is to the limit, so it can wrap up instead of crashing. Add a key to the state with the type `RemainingSteps`:

```python
from langgraph.managed import RemainingSteps

class VacuumState(TypedDict, total=False):
    rooms_cleaned: int
    status: str
    remaining_steps: RemainingSteps
```

LangGraph fills it in before every step with the number of steps left. You never set it yourself. The last step that can run sees `1`. So `route_vacuum` sends the robot to `dock` when 2 or fewer steps are left, which leaves room for `dock` to run. With a limit of 6 it cleans 4 rooms, and with 10 it cleans 8, and neither run raises an error.

**Can you change the limit while the graph is running?** No. LangGraph reads it from the config once, when `invoke()` starts, and it stays fixed for that run. If a loop needs more room, pass a bigger limit the next time you call `invoke()`. Inside the run, the most a node can do is read `remaining_steps` and plan around it.

## Do: exercise 2, a bouncing ball

**Open `exercises/ex2_bouncing_ball.py`.** A dropped ball bounces to three quarters of its last height each time, until it stops. Dropped from high enough, it bounces for a long time. The graph is done. Write `drop_ball()`, which runs the graph with a recursion limit and gives up if it's reached. Its docstring has the details.

```bash
uv run pytest -k ex2
```

---

## Quiz: check what stuck

Eight quick questions on loops. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A loop is a router that can send the graph back to an earlier node, or to the same node.
2. Every loop needs a node that makes progress, and a router that knows when to stop.
3. The recursion limit stops a run after a number of steps, and raises `GraphRecursionError`. It counts every step of the whole run, not the repeats of one node.
4. Set it in the config: `invoke(state, {'recursion_limit': 10})`. It's fixed for the whole run. Always set your own on a graph that loops.
5. Size it yourself: steps before + steps per lap x most laps + steps after, plus one, plus headroom.
6. End loops with your own counter checked by a router. The recursion limit is the safety net.
7. A `RemainingSteps` key lets a node or router see how many steps are left, and wrap up in time.
8. You can catch `GraphRecursionError` when giving up is a normal outcome.

**Tomorrow:** `Command`, which lets a node change the state and choose where to go next, in one return.
