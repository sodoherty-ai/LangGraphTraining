# Day 4: Choosing the right tool, and debugging branches

**Today:** when to use a normal edge, a router or a `Command`, and how to find out which way a graph really went.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week03_branching_and_loops/day4_choosing_and_debugging
```

You now have three ways to say what runs next. That raises two questions: which one should you use, and when a branching graph goes the wrong way, how do you find out where? Today answers both, and then you'll fix a buggy graph and build one from scratch.

---

## Learn: which one should I use?

| Use | When | Example |
|---|---|---|
| A normal edge | The next node is always the same | the troll bridge's `cross` node always goes to `END` |
| A router and a conditional edge | The choice only **reads** the state, and the node before it doesn't need to know about it | sending a ticket to the right team |
| A `Command` | The node that makes the choice also **changes the state** because of it | the troll takes the toll **and** lets you across |

Some rules of thumb:

- **Start with a router.** It keeps nodes simple (they just return dicts), and the graph's shape is all in one place, in `build_graph()`. A router is also the easiest thing to test: it's a function that returns a string.
- **Use a `Command` when a router would repeat the node's work.** If the router would have to redo the check the node just did, or the node has to store an extra key just so the router can read it, a `Command` is clearer.
- **Never mix them on the same node.** A node that returns a `Command` shouldn't have normal or conditional edges out of it as well. Yesterday's gotcha showed what happens.

This week's capstone uses all three, so you'll see each one in its natural place.

## Learn: finding out which way it went

When a branching graph gives the wrong answer, the first question is always "which nodes actually ran?". You have three tools:

1. **Draw it.** `graph.get_graph().draw_mermaid()` shows every path the graph **could** take. If a path you expect is missing, or there's one you didn't expect, you've found your bug before running anything. (A missing dotted line often means a router or `Command` without its `Literal` type hint.)
2. **Stream it.** `stream_mode='updates'` gives one update per node that ran, as `{node_name: what_it_returned}`. That shows the path the graph **did** take.
3. **Test the deciders on their own.** Routers and `Command` nodes are just functions. Call them with a hand-made state and check what they return, without running the graph at all.

**Open `demos/which_way.py` in your editor.** A post office sorts parcels: light ones go by post, and heavy ones are weighed again, in a loop, until two weighings agree. The numbered comments match these points. Run it:

```bash
uv run demos/which_way.py
```

```
{'weigh': {'weighings': [5]}}
{'weigh_again': {'weighings': [6]}}
{'weigh_again': {'weighings': [6]}}
{'by_van': {'sent_by': 'van'}}
Light parcel: ['weigh', 'by_post']
Heavy parcel: ['weigh', 'weigh_again', 'weigh_again', 'by_van']
```

1. Each streamed update is a dict with one key: the name of the node that ran.
2. `path_taken()` keeps just those names. It's a handy helper to copy into your own projects.
3. The path on its own is often all you need. The tests for today's exercises use the same helper. Open `tests/test_exercises.py` to see it.

### The mistakes you've met this week

When a branching graph misbehaves, it's usually one of these:

| Symptom | Likely cause |
|---|---|
| The graph stops early, with an "unknown channel" warning | A router or `Command` returned a name that isn't a node. Add the `Literal` hint to a router, and check the spelling. |
| `KeyError` naming a node | The same typo, caught by a router's `Literal` hint or path map. |
| A node runs that shouldn't | A normal edge left over next to a router or a `Command`. |
| `InvalidUpdateError: Can receive only one value per step` | Two nodes ran in the same step and both set the same key. Usually the leftover edge above. (Week 13 shows how to run nodes side by side on purpose.) |
| `GraphRecursionError` | A loop that never stops: the node isn't making progress, or the router's stop condition is wrong. |

## Do: exercise 1, fix the library

**Open `exercises/ex1_fix_the_library.py`.** A library helper lends books, takes them back, and puts readers on a waitlist. It has three bugs, and each one is described in the docstring of the function where it shows up. Run the file first to see the trouble:

```bash
uv run exercises/ex1_fix_the_library.py
```

Then draw the graph, stream it, and fix the bugs one at a time. The tests are named after the bugs, so you can check each one as you go:

```bash
uv run pytest -k bug1
uv run pytest -k ex1
```

---

## Do: exercise 2, the riddle door

**Open `exercises/ex2_riddle_door.py`.** This time you write the whole graph. A stone door asks a riddle, and the player's guesses are passed in up front as a list. The graph tries them one at a time, until the door opens or the player runs out of tries. Every function has a docstring saying what it must do. `check_guess` already has its `Command` return type, as a hint for how to build it.

```bash
uv run pytest -k ex2
uv run exercises/ex2_riddle_door.py
```

If the tests fail, use `path_taken()` from the demo to see which way your graph went.

---

## Quiz: check what stuck

Six quick questions on choosing and debugging. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A normal edge when the next node never changes, a router when the choice only reads the state, and a `Command` when the choice and the update belong together.
2. Never give a node that returns a `Command` other edges out of it.
3. Draw the graph to see where it **could** go, and stream it to see where it **did** go.
4. Test routers and `Command` nodes directly, as plain functions.
5. Learn the symptoms: an early stop, a `KeyError`, an extra node, `InvalidUpdateError`, and `GraphRecursionError`.

**Tomorrow:** the capstone. Your hero gets a map to explore, with locked doors, a trap, and a maze to get lost in.
