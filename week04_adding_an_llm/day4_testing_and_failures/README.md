# Day 4: Testing and failures

**Today:** how fake models make LLM code testable, how to write your own tests, and what to do when a model call fails or gives you nonsense.
**Time:** about 55 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week04_adding_an_llm/day4_testing_and_failures
```

All week, the tests have used a `fake_model` instead of a real one. Today you'll see how that works, write some tests yourself, and deal with the two ways a model call goes wrong: it fails, or it answers badly.

---

## Learn: fake models

A test needs to give the same result every time. A real model doesn't: ask twice and you get two different answers. It also costs money, needs a key and an internet connection, and takes a second or two per call. So tests use a **fake model**: an object with the same methods as a real one, which gives replies you chose in advance.

**Open `demos/fake_models.py` in your editor.** It doesn't need `.env`. Run it:

```bash
uv run demos/fake_models.py
```

```
Section 1: Hello, Mara!
Section 1: Well met, Tam.
Section 2: {'name': 'Bram', 'greeting': 'Greetings, Bram!'}
Section 3: StopIteration, the fake has no replies left
Section 4: with_structured_output is not implemented for this model.
```

1. **`GenericFakeChatModel`** comes with LangChain. Give it the replies in order, wrapped in `iter()`. Whatever you send it, it gives the next reply.
2. **A graph can't tell the difference.** Pass the fake in the context, and the graph runs exactly as it would with a real model. This is why the model goes in the context, and not inside the node.
3. **It runs out.** Give it one reply per call your code will make.
4. **It can't do structured output** on its own.

The `fake_model` fixture you've seen in this week's tests fills those gaps. Now you're ready to read it. **Open `conftest.py` at the top of the repo, and find the "Fake chat models" part at the bottom.** It's a `GenericFakeChatModel` with three extras:

- It saves every list of messages it's sent in `.prompts`, so a test can check what the prompt was.
- It supports `with_structured_output()`. Give it a Pydantic object, and it pretends the model sent that object back, the same way a real model does (as a "tool call", which you'll meet properly next week).
- It gives a clear error when it runs out, and an exception in the list is raised instead of returned, so a test can make a call fail.

**What should a test of LLM code check?** Not the model. You can't test what a real model will say, and you don't need to: that's the provider's job. Test **your** code around it: that the prompt has the right things in it, that the reply ends up in the right place in the state, that the router goes the right way for each answer, and that a bad answer doesn't crash anything.

## Do: exercise 1, test the fortune teller

**Open `exercises/ex1_test_the_fortune_teller.py`.** The fortune teller graph at the top is finished. Below it are three **checks** for you to write, each a function that runs the graph with a `GenericFakeChatModel` and uses `assert` to say what should be true. Their docstrings say what each one checks.

A check is a test: a function that does nothing if all is well, and raises `AssertionError` if not. They're called checks here because the tests in `tests/` run them twice: once on the real fortune teller, where they must pass, and once on a broken copy, where they must **catch the bug**. A test that never fails is no use.

```bash
uv run pytest -k ex1
```

If a "passes on the real fortune teller" test fails, your check is wrong. If a "catches" test fails, your check isn't strict enough to notice the bug.

## Learn: when things fail

A model call can go wrong in three ways:

| What happens | Example | What to do |
|---|---|---|
| **The call fails** | The internet drops, the provider is busy, you hit a rate limit | Try again, after a short wait |
| **The reply is the wrong shape** | You asked for a `Spell`, and got a chatty sentence instead | Catch it, and fall back to something safe |
| **The reply is the right shape, but wrong** | The model says the door is open when it's locked | Don't let the model decide things your code can check. More below. |

**Open `demos/when_things_fail.py` in your editor.** It uses fakes to act out the first two, so it doesn't need `.env`. Run it:

```bash
uv run demos/when_things_fail.py
```

```
Section 1: asking a flaky model
  ...the call failed
  ...the call failed
Section 1: Bright and clear.
Section 2: rainy
Section 2: unknown
```

1. **A retry policy.** `add_node(ask, retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1))` tells LangGraph: if this node raises an error, run it again, up to 3 attempts in all. It waits `initial_interval` seconds before the first retry, and twice as long each time after. If every attempt fails, the error is raised as normal. By default it retries most errors, but not the ones that are bugs in your code, like `KeyError` or `ValueError`, because trying again won't fix those. (The Claude and OpenAI libraries also retry a couple of times on their own, before LangGraph ever sees an error.)
2. **`include_raw=True`.** Normally `with_structured_output()` raises an error when the reply doesn't fit your class. With `include_raw=True`, it returns a dict instead, and `result['parsed']` is your object, or `None` if it went wrong. Then the node picks a safe fallback, here `'unknown'`.

The third kind, a well-formed but wrong answer, can't be caught by code. The fix is design: **let the model do what only a model can do**, like understanding words or writing descriptions, and keep the facts in your own code. A model can say the player wants to open the east door. Your code decides whether it's locked. You'll do exactly that in the capstone.

## Do: exercise 2, cast a spell

**Open `exercises/ex2_cast_a_spell.py`.** Write the `understand` node with `include_raw=True`, and add a retry policy in `build_graph()`. The `cast` node is done, and fizzles when there's no spell.

```bash
uv run pytest -k ex2
```

Then try some spells on a real model, including one that makes no sense:

```bash
uv run exercises/ex2_cast_a_spell.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A fake model gives replies you chose, so tests are free, fast and give the same result every time.
2. Test your code around the model (the prompt, the state, the routing, the fallbacks), not the model itself.
3. A good test passes on working code and fails on broken code.
4. `RetryPolicy` on a node retries a failed call. `include_raw=True` lets you fall back when the reply is the wrong shape.
5. Keep facts in your code. Use the model for understanding and writing.

**Tomorrow:** the capstone. Lanternfell gets a narrator, and understands what the player types.
