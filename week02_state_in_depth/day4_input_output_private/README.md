# Day 4: Input, output and private state

**Today:** how to control what goes into a graph, what comes out of it, and what nodes pass to each other privately.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week02_state_in_depth/day4_input_output_private
```

Up to now, `invoke()` has always handed back the whole state: the answer, and every bit of working-out the nodes did on the way. That's handy while you're learning, but it's not what you want once other code calls your graph. A caller wants to know **what to pass in** and **what comes back**, and nothing else. Today you'll give a graph a clean public face.

---

## Learn: input and output schemas

A graph can have three state classes:

| Class | What it's for |
|---|---|
| The **overall state** | Every key any node uses. You've written these all along. |
| The **input schema** | The keys a caller is allowed to pass in. |
| The **output schema** | The keys `invoke()` returns. |

You pass the two schemas to `StateGraph` along with the overall state:

```python
builder = StateGraph(QuoteState, input_schema=QuoteInput, output_schema=QuoteOutput)
```

Everything else stays the same. Nodes still read and write the overall state.

**Open `demos/travel_quote.py` in your editor.** A coach company quotes a price for a trip. The caller passes a destination and how many people are going. The nodes work out the distance and a price per person on the way to the final price. The numbered comments in the file match the points below. Run it:

```bash
uv run demos/travel_quote.py
```

```
Without schemas: {'destination': 'Stonebridge', 'party_size': 3, 'distance': 30, 'price_per_person': 60, 'price': 180, 'message': '3 to Stonebridge: 180 gold'}
With schemas: {'price': 180, 'message': '3 to Stonebridge: 180 gold'}
Accepts: ['destination', 'party_size']
Returns: ['price', 'message']
```

1. `QuoteState` is the overall state, with every key.
2. `QuoteInput` is the input schema. Keys a caller passes that **aren't** in it are ignored, the same way unknown keys from a node were dropped in week 1.
3. `QuoteOutput` is the output schema. `invoke()` returns only these keys.
4. `build_graph()` passes both schemas to `StateGraph` when `with_schemas` is `True`, so the demo can show both versions.
5. Without schemas, you get all the working-out back.
6. With schemas, you get just the answer. The nodes did exactly the same work.
7. A graph can describe its input and output, using `get_input_jsonschema()` and `get_output_jsonschema()`. You won't need these yet, but later in the course, other tools use them to find out what a graph expects.

Why bother? Once your graph has a public face, you can change its insides (rename `price_per_person`, add a step) without breaking anyone who calls it. It also tells the next person exactly how to use it.

## Do: exercise 1, the potion shop's public face

**Open `exercises/ex1_potion_shop.py`.** The potion graph works, but it returns all of its working-out. Run it to see:

```bash
uv run exercises/ex1_potion_shop.py
```

Fill in `PotionInput` and `PotionOutput`, then pass them to `StateGraph` in `build_graph()`. The docstrings say what goes in each.

```bash
uv run pytest -k ex1
```

---

## Learn: private state

Sometimes one node needs to hand something to the next, but it doesn't belong in the graph's state at all. Think of a password, a temporary working value, or a draft that nobody else should rely on. For that, LangGraph has **private state**.

**Open `demos/private_note.py` in your editor.** A guard picks today's password and passes it to the door. Run it:

```bash
uv run demos/private_note.py
```

```
Result: {'visitor': 'Ada', 'door': "opens to the word 'swordfish'"}
Sneaky: {'visitor': 'Bo', 'door': "opens to the word 'swordfish'"}
```

The numbered comments in the file match these points:

1. `DoorState`, the graph's state, has no `password` key.
2. `GuardNote` is a separate `TypedDict` with just the private key, `password`.
3. The `guard` node returns `{'password': ...}`, as if `password` were a normal key.
4. The `door` node's type hint says it takes a `GuardNote`. **That type hint is what does it.** LangGraph reads it, and creates a private `password` key that `guard` can write and `door` can read. The door sees only what's in `GuardNote`, not the visitor.
5. The password never appears in the result.
6. A caller can't pass one in, either.

If you leave out step 4's type hint, LangGraph doesn't know about `password`. It's quietly dropped, just like any unknown key, and the door fails with a `KeyError`. Exercise 2 starts from exactly that.

Private here means "not part of the graph's state". It isn't hidden from you as the developer. If you stream the graph with `stream_mode='values'`, you'll still see it.

## Do: exercise 2, the secret recipe

**Open `exercises/ex2_secret_recipe.py`.** The cook picks a secret ingredient for the stew. Run it first, and you'll get the `KeyError`:

```bash
uv run exercises/ex2_secret_recipe.py
```

Fill in `RecipeNote`, then change the type hint on `brew()`, as its docstring says. Then check:

```bash
uv run pytest -k ex2
```

---

## Quiz: check what stuck

Six quick questions on schemas and private state. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A graph can have an overall state, an input schema and an output schema.
2. The input schema limits what a caller can pass in. Other keys are ignored.
3. The output schema limits what `invoke()` returns. Nodes still use the overall state.
4. Private state passes a value between nodes without putting it in the graph's state. A node's type hint is what creates the private key.

**Tomorrow:** the capstone. Lanternfell gets an inventory, an adventure log, and a public face for each turn of the game.
