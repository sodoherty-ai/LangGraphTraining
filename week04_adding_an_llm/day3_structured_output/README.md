# Day 3: Structured output

**Today:** how to get a reply back as a Pydantic object instead of free text, and how to let a model make a decision your router can trust.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week04_adding_an_llm/day3_structured_output
```

Yesterday the quest title came back with quote marks you didn't ask for. That's a small problem with a title. It's a big one if your code needs to read a number, a yes or no, or the name of the next node. Text is for people. Code needs **structure**.

---

## Learn: with_structured_output

You met Pydantic in week 2, for checking the state. Today it describes the shape you want back from the model.

**Open `demos/booking.py` in your editor.** Run it:

```bash
uv run demos/booking.py
```

```
RoomBooking(name='Tam', nights=2, room='double', breakfast=True)
Tam stays 2 nights. Breakfast: True
```

The numbered comments match these points:

1. **The shape, as a Pydantic class.** Each field has a type, and a `Field(description=...)`. The class docstring and the descriptions describe the shape to the provider, so write them for the model to read.
2. **`with_structured_output(RoomBooking)`** wraps the model. The wrapped model takes the same input, but returns a `RoomBooking` instead of a message. It's sent a short `SystemMessage` saying what to do, then the guest's message.
3. **A real Python object.** `booking.nights` is an `int`, so you can do sums with it. `booking.room` is one of three words, so you can compare it. Nobody had to write code to pick through the text.

Look at how much the model worked out: "a big room" became `'double'`, "eggs in the morning" became `breakfast=True`, and "the weekend" became `2`. That's the real power of an LLM in your code: turning messy human words into clean data.

**How it works.** Under the hood, the model classes (from LangChain, the library LangGraph is built on) ask the provider to reply in a fixed format that matches your class, using a feature called tool calling or JSON schema mode (Claude uses the first, OpenAI and Ollama the second by default). Then Pydantic checks the result, exactly like it checked your state in week 2. You don't need to know which method is used, because `with_structured_output()` handles it.

**Always say what you want in the prompt too.** With Claude and OpenAI, the model reads your class and its descriptions. Ollama is different: it uses the class only to force the reply into the right shape, and the model **never sees the descriptions**. If the prompt is just the guest's message, an Ollama model has no idea what you're asking, and fills the fields with guesses. So every structured call in this course sends a short `SystemMessage` saying what the job is, and the descriptions add the detail. That works the same on every provider.

**Tips for a good schema:**

- Use `Literal` when there's a fixed list of answers. The model can only pick from the list.
- Use `Field(ge=1)` and the other checks from week 2 to catch nonsense.
- Write a description for every field, even when the name seems obvious.
- Keep it small. A few clear fields work better than twenty.

## Do: exercise 1, a potion order

**Open `exercises/ex1_potion_order.py`.** Write the `PotionOrder` class's three fields, then the `read_order` node. Both have their instructions in their docstrings. The `add_up` node is done for you, and works out the price from the order.

```bash
uv run pytest -k ex1
```

Then run it with a real model:

```bash
uv run exercises/ex1_potion_order.py
```

## Learn: a model that makes decisions

In week 3, your routers decided with plain Python: an `if` on a number or a word. But some decisions need judgement. Is this letter a complaint? Is this traveller a threat? An `if` can't tell. A model can.

The trick is to keep the two jobs apart. The **model** makes the judgement, as structured output, and a node stores it in the state. Then a **router**, plain Python just like week 3, reads it and picks the next node.

**Open `demos/sort_the_post.py` in your editor.** Run it:

```bash
uv run demos/sort_the_post.py
```

```
complaints: Your complaint has been noted, and filed.
  weddings: Congratulations! The chapel is free on Saturdays.
     taxes: The tax office will write back within a month.
```

1. **`Sorting` has one `Literal` field.** The model can only answer `'taxes'`, `'complaints'` or `'weddings'`.
2. **The `sort_letter` node** asks the model, with a system prompt naming the three desks, and stores the `Sorting` in the state.
3. **The router** just returns `state['sorting'].desk`. Because of the `Literal`, it's always a real node name. The router is as simple and testable as any in week 3.

Why not ask the model for the node name directly, inside the router? Because a router shouldn't do slow, costly work, and it shouldn't change the state. This way the judgement is saved in the state, where you can see it, stream it and test it.

## Do: exercise 2, the gate guard

**Open `exercises/ex2_the_gate_guard.py`.** The `Judgement` class is done. Write the `judge` node, the `route_by_intent` router, and the one missing line in `build_graph()`.

```bash
uv run pytest -k ex2
```

Then try it on three travellers:

```bash
uv run exercises/ex2_the_gate_guard.py
```

The `reason` field isn't used by the graph. It's there for you. Asking the model to explain itself makes its judgements easier to check, and often makes them better too.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. `model.with_structured_output(MyClass)` returns a `MyClass` object instead of a message.
2. The class and its field descriptions describe the shape. Always say what you want in a system prompt too, because some providers (Ollama) never show the descriptions to the model.
3. `Literal` fields limit the answer to a fixed list, and Pydantic checks catch nonsense.
4. To let a model make a decision: a node stores its structured judgement in the state, and a plain router reads it.

**Tomorrow:** testing with fake models, and what to do when a model gets it wrong.
