# Day 1: Conditional edges

**Today:** how a graph chooses which node to run next, based on the state.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week03_branching_and_loops/day1_conditional_edges
```

Every graph so far has been a straight line: the same nodes, in the same order, every time. Last week's capstone showed the problem with that. Every action node ran on every turn, and most of them had to check the verb and return `{}`. Today you'll learn how a graph **branches**, so that only the right node runs.

---

## Learn: routers and conditional edges

A normal edge says "after A, always go to B". A **conditional edge** says "after A, ask a function where to go next". That function is called a **router** (or routing function).

A router is ordinary Python. It takes the state and returns the **name** of the node to run next:

```python
def route_by_weather(state: TripState) -> Literal['pack_umbrella', 'pack_sunhat', 'pack_a_book']:
    if state['weather'] == 'rain':
        return 'pack_umbrella'
    if state['weather'] == 'sun':
        return 'pack_sunhat'
    return 'pack_a_book'
```

Then you attach it with `add_conditional_edges`:

```python
builder.add_conditional_edges('check_weather', route_by_weather)
```

Read that as "after `check_weather`, call `route_by_weather`, and go wherever it says".

Two things make a router different from a node:

- **A router doesn't change the state.** It only reads it and makes a decision. If you need to change something, do it in a node before the router.
- **A router returns a name, not a dict.** It can also return `END` to finish the graph straight away.

### Naming routers

A router never shows up as a box in the graph drawing. It's hidden inside the dotted lines. So when you read someone's code, it can be hard to tell which functions are nodes and which are routers.

In this course, **every router's name starts with `route_`**: `route_by_weather`, `route_ticket`, `route_after_room`. When you see `route_` you know straight away that the function only reads the state and returns a name. LangGraph doesn't care what you call it. This is just a habit that makes graphs easier to read, and you'll see it in every week from here on.

**Open `demos/weather.py` in your editor.** The numbered comments in the file match these points. Run it:

```bash
uv run demos/weather.py
```

```
Rain: {'weather': 'rain', 'packed': 'an umbrella'}
sun: {'weather': 'sun', 'packed': 'a sunhat'}
snow: {'weather': 'snow', 'packed': 'a book, and you stay at home'}

Saved the drawing to weather_graph.md
```

1. `route_by_weather` is the router.
2. `add_conditional_edges` attaches it after `check_weather`. There are no normal edges out of `check_weather`, because the router decides.
3. Each branch still needs its own way to `END`.
4. The same graph takes three different paths for three different inputs. Only one packing node runs each time.
5. The demo saves a drawing of the graph to `demos/weather_graph.md`, the same way as week 1. Open it in PyCharm or VS Code and switch to the preview (or paste the mermaid text into [mermaid.live](https://mermaid.live)). It should look like this:

```mermaid
graph TD;
	__start__([__start__]) --> check_weather(check_weather);
	check_weather -.-> pack_a_book(pack_a_book);
	check_weather -.-> pack_sunhat(pack_sunhat);
	check_weather -.-> pack_umbrella(pack_umbrella);
	pack_a_book --> __end__([__end__]);
	pack_sunhat --> __end__;
	pack_umbrella --> __end__;
```

The conditional edges are the **dotted lines**, one for each place the router could send the graph. The solid lines are normal edges. Notice there's no box for `route_by_weather`: the router lives inside the dotted lines. Get into the habit of drawing every graph you build. It's the quickest way to check its shape.

### Why the `Literal` type hint matters

`Literal['pack_umbrella', 'pack_sunhat', 'pack_a_book']` is the same kind of type hint as the hero classes in week 1. It lists the exact values the router can return. LangGraph reads it, and uses it for two things:

- **The drawing.** That's how LangGraph knows to draw three dotted lines. Without the hint, it can't tell where the router might go.
- **Catching typos.** You'll see this in the next demo.

So always give a router a `Literal` return type, listing every node it can return. (Use `'__end__'` in the list if it can return `END`, because `END` is just the text `'__end__'`.)

## Do: exercise 1, ticket triage

**Open `exercises/ex1_ticket_triage.py`.** A help desk graph reads a support ticket and sends it to the right team. Write `route_ticket()` by following its docstring, then add the one missing line in `build_graph()`.

```bash
uv run pytest -k ex1
```

Then run the file to see three tickets go three different ways:

```bash
uv run exercises/ex1_ticket_triage.py
```

It also saves a drawing to `exercises/ticket_graph.md`. Open the preview and check it: you should see **three dotted lines** out of `read_ticket`, one to each team. If you see one solid line, you used `add_edge` instead of `add_conditional_edges`.

---

## Learn: path maps, and typos

**Open `demos/path_maps.py` in your editor.** It builds the same small door graph three times, with a different router each time. Run it:

```bash
uv run demos/path_maps.py
```

```
Section 1: {'knock': 'knock knock knock', 'result': 'the door opens'}
Section 1: {'knock': 'BANG', 'result': 'the door stays shut'}
Task listen with path ('__pregel_pull', 'listen') wrote to unknown channel branch:to:open_dor, ignoring it.
Section 2: {'knock': 'knock knock knock'}
Section 3: KeyError for 'open_dor'
```

**Section 1, a path map.** Sometimes a router reads better if it returns a short label, like `'friend'` or `'stranger'`, rather than a node name. Then you pass a **path map** as the third argument, a dict that turns each label into a node name:

```python
builder.add_conditional_edges('listen', route_friend_or_stranger, {'friend': 'open_door', 'stranger': 'stay_shut'})
```

A path map also keeps the router separate from the node names. You can rename a node without touching the router.

**Section 2, a typo with no type hint.** The router returns `'open_dor'`, which isn't a node. There's **no error**. LangGraph prints a warning (the "unknown channel" line), and the graph just stops, with no result. In a big graph, that's a very confusing bug.

**Section 3, the same typo with a `Literal` hint.** Now LangGraph knows which names are allowed, so the typo is a `KeyError` that you can't miss.

A path map protects you the same way, because LangGraph knows the allowed labels from its keys. So: **always give a router a `Literal` hint, or a path map.**

## Do: exercise 2, quiz results

**Open `exercises/ex2_quiz_results.py`.** This router returns a label (`'distinction'`, `'pass'` or `'fail'`), and you'll add the conditional edge with a path map. Both parts have instructions in their docstrings.

```bash
uv run pytest -k ex2
```

---

## Quiz: check what stuck

Six quick questions on conditional edges. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A **router** reads the state and returns the name of the next node, or `END`. It doesn't change the state.
2. `add_conditional_edges(source, router)` runs the router after `source`, and goes where it says.
3. Give every router a `Literal` return type. It draws the graph properly, and turns a typo into an error.
4. A **path map** lets a router return short labels, and turns them into node names.
5. A router that returns an unknown name, with no hint or path map, makes the graph stop quietly. That's why point 3 matters.

**Tomorrow:** edges that point backwards, which make loops, and how to stop a loop that never ends.
