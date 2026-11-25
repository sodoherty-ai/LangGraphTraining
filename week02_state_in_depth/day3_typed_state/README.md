# Day 3: Typed state

**Today:** two other ways to write the state class, using a dataclass or a Pydantic model, and when each one is worth it.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week02_state_in_depth/day3_typed_state
```

So far every state has been a `TypedDict`. That's the most common choice, and it's what most LangGraph examples use. But a `TypedDict` is just a dict with type hints. Nothing checks the values, and nothing fills in a missing key. Sometimes you want more than that.

---

## Learn: the same state, three ways

LangGraph accepts three kinds of state class:

| Kind | What it is | Defaults | Checks the values |
|---|---|---|---|
| `TypedDict` | a dict with type hints | no | no |
| `dataclass` | a class from Python's `dataclasses` module | yes | no |
| Pydantic `BaseModel` | a class from the Pydantic library | yes | yes, and converts where it can |

Pydantic is a popular library for checking data. It's already installed, because LangGraph uses it. You'll use it again in week 4, to get structured answers out of an LLM.

Whichever you pick, two things stay the same:

- **Nodes still return a dict** of the keys they changed.
- **`invoke()` still returns a dict.**

What changes is what a node **receives**. With a dataclass or a Pydantic model, the node gets an object, so you read it with a dot: `state.level` instead of `state['level']`.

**Open `demos/typed_state.py` in your editor.** It has a hero written three ways, one per section, with a `level_up` node for each. The `run()` helper is the same as day 1's, except that when a run fails it prints the error instead of stopping. Run it:

```bash
uv run demos/typed_state.py
```

```
1. TypedDict: {'name': 'Ada', 'level': 2}
1. level is text: TypeError: can only concatenate str (not "int") to str
2. dataclass: {'name': 'Ada', 'level': 2}
2. no name: TypeError: DataclassHero.__init__() missing 1 required positional argument: 'name'
2. level is text: TypeError: can only concatenate str (not "int") to str
3. Pydantic: {'name': 'Ada', 'level': 4}
3. level is text: ValidationError: Input should be a valid integer, unable to parse string as an integer
3. level is 0: ValidationError: Value error, level must be 1 or more
4. then a node: ValidationError: Value error, level must be 1 or more
4. last node: {'name': 'Ada', 'level': -5}
```

Find each section in the file as you read what it shows.

**Section 1, `TypedDict`.** A level of `'seven'` gets all the way into the node, and only fails when the node tries `'seven' + 1`. In a bigger graph, that could be many nodes after the bad value came in, which makes it hard to see where it came from.

**Section 2, dataclass.** The fields have defaults, so the first run only passes a name, and the node sees `level` as 1. Leaving out `name`, which has no default, fails straight away. But a dataclass doesn't check types, so `'seven'` still gets into the node.

Look at the result of the first run, though: `items` isn't in it. Defaults fill in what a **node sees**. They aren't added to the result unless a node returns them.

A list default is written `field(default_factory=list)`, not `= []`. That gives every hero their own new list. Python refuses `= []` in a dataclass, because one list would be shared by every hero.

**Section 3, Pydantic.** Pydantic checks the input before any node runs. The text `'3'` is **converted** to the number 3, so the node works and the hero ends up at level 4. `'seven'` can't be converted, so it's refused with a clear message saying which field is wrong.

The `level_is_positive` method is a **validator**. Pydantic runs it on `level` and refuses the value if it raises `ValueError`, which is how `0` was rejected. The pattern looks like this:

```python
@field_validator('level')
@classmethod
def level_is_positive(cls, value: int) -> int:
    if value < 1:
        raise ValueError('level must be 1 or more')
    return value
```

Copy it as it is. `@field_validator('level')` says which field it checks. `@classmethod` is needed by Pydantic, and means the method gets the class (`cls`) rather than a hero. The validator must return the value at the end, or the field ends up as `None`.

**Section 4** is the catch. Pydantic checks the state when a node **reads** it, not when a node **returns** an update. So `break_the_level` can return a level of -5. If another node runs after it, the bad value is caught as that node reads the state. If it's the last node, nothing checks it, and -5 ends up in the result. The same goes for conversion: the converted value is what nodes see, while the result keeps exactly what was passed in or returned.

## Do: exercise 1, a dataclass hero

**Open `exercises/ex1_dataclass_hero.py`.** Give the dataclass its defaults, then write the `train()` node. The docstrings say what's needed.

```bash
uv run pytest -k ex1
```

---

## Learn: which one should I use?

| Use | When |
|---|---|
| `TypedDict` | Most of the time. It's light, it's what most examples use, and the data comes from your own code. |
| `dataclass` | You want defaults, so callers can pass less, and attribute access (`state.level`). |
| Pydantic | Data comes from **outside** your code (a user, a web request, an LLM) and you want bad values refused at the door, with a clear message. |

You can also mix them. Reducers work with all three, using `Annotated` exactly as on day 1. The course keeps using `TypedDict` for most graphs, and uses Pydantic where data comes from outside.

## Do: exercise 2, a shop order that checks itself

**Open `exercises/ex2_shop_order.py`.** The state is an order at a shop, written as a Pydantic model. Fill in the two validators by following their docstrings, so that an order for something the shop doesn't sell, or a silly quantity, is refused before the node runs.

Run the file first. The second order asks for a dragon, and fails deep inside the node with a `KeyError`:

```bash
uv run exercises/ex2_shop_order.py
```

When your validators work, the same run fails at the door with `we do not sell dragon` instead, which is much easier to understand. Then check:

```bash
uv run pytest -k ex2
```

---

## Quiz: check what stuck

Six quick questions on typed state. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. The state class can be a `TypedDict`, a dataclass or a Pydantic model. Nodes still return dicts, and `invoke()` still returns a dict.
2. With a dataclass or Pydantic, nodes read the state with a dot: `state.level`.
3. Defaults fill in what nodes see, but aren't added to the result unless a node returns them.
4. Pydantic checks and converts the state as each node reads it. Validators add your own rules.
5. An update returned by the last node isn't checked.
6. Use `TypedDict` by default, and Pydantic when data comes from outside your code.

**Tomorrow:** giving a graph a public face, with input and output schemas and private state.
