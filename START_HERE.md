# Start here

Welcome. Over the next few months you'll go from never having used LangGraph to building AI agents that can plan, use tools, remember things, ask a human for permission, recover from crashes, and run in production.

You won't get there by reading. You'll get there by building one thing, a little at a time, every day.

## What you'll build

**Grafholt** is a small fantasy text adventure. You'll start it in week 1 by writing a hero creator that rolls your stats and prints a character sheet. No AI yet, just the bones.

Then it grows. Your hero explores rooms. An AI narrator starts describing the world. A game master agent rolls dice and tracks your inventory. You'll be able to save the game, rewind a bad decision, and meet characters who remember you next time.

Around week 10, Grafholt "launches", and the work turns professional. Real players need support, the game needs to survive outages, you need to prove the AI follows the rules, and in the end you deploy it as a proper service. Those are the same problems you'd solve building an agent at work. By then you'll have the skills, and a fun project to practise on.

The last part of the course is a set of expert challenges: bigger, open-ended projects with a brief and some tests, and no step-by-step guide.

## Is this course for you?

You'll be fine if you can:

- write Python functions and classes, and use lists and dicts without thinking about it
- read type hints like `list[str]` and `dict[str, int]`
- run commands in a terminal (`cd`, `ls`, running a script)
- use git to clone a repo and commit your work

You do **not** need to know:

- anything about AI, LLMs or agents
- LangChain or LangGraph
- pytest (it's explained below)
- web frameworks, databases or Docker (they come up later and are explained when they do)

**From week 4 you'll also need a model to talk to.** That's an API key for Claude (Anthropic) or OpenAI, which costs a few cents a week with the small models the course uses, or [Ollama](https://ollama.com), which is free and runs on your own computer. Week 4 walks you through setting it up. Weeks 1 to 3 need nothing but Python.

If you're new to Python itself, do a beginner Python course first and come back. This course moves fast through plain Python so it can spend its time on LangGraph.

## How the course works

**One concept a week.** Each week takes one idea, like "state", "tools" or "memory", and goes deep on it.

**Each week is split into days.** A day is a short lesson of 40 to 60 minutes, and a few capstone days take up to 2 hours. Every day follows the same rhythm:

1. **Learn**: a short explanation of one idea, with a demo you run yourself.
2. **Do**: an exercise on that idea, straight away, while it's fresh.
3. **Check**: run the tests to see if you got it.

Then the next idea, the same way. You never read three pages before you get to write code.

The last day of each week is the **capstone day**, where you add that week's idea to Grafholt.

You can do a day a day, or a whole week in a weekend. The days are there so you always have a natural place to stop.

**Lots of help early, less later.** The first time you meet an idea, the lesson walks you through it step by step, and the exercises tell you almost exactly what to type. When the same idea comes back weeks later, you'll get a goal and some hints instead. That's on purpose. By the end, you'll be working from a short brief like you would at work.

## Getting ready

If you're reading this in the course page, you've already done the setup. Running `uv run browse.py` the first time installed everything the course needs into a private `.venv` folder inside the course folder: Python 3.14, LangGraph, pytest, and your capstone project, `grafholt`. Nothing was installed globally.

Reading this somewhere else, like on GitHub? Follow the three steps in [README.md](README.md) first, and carry on in the course page.

### 1. Run things with uv

[uv](https://docs.astral.sh/uv/) is the tool you installed to get here. It manages Python versions, installs packages, and runs your code inside the course's own environment, in place of `pip`, `venv` and `pyenv`.

Run everything through `uv run`, which makes sure the command uses that environment. It works from any folder inside the course:

```bash
uv run some_script.py      # run a Python file
uv run -m grafholt       # run a package (you'll build this one)
uv run pytest              # run a tool installed in the project
uv run python              # open a Python shell
```

You don't need to type `python` before a `.py` file. uv sees the `.py` and runs it with the project's Python.

### 2. Set up your editor

Any editor works. In **PyCharm**: open the course folder, go to Settings > Python Interpreter, and pick the `.venv` folder in it. In **VS Code**: install the Python extension, open the course folder, and pick the `.venv` interpreter when it asks.

### 3. Open a second terminal

The terminal you ran `browse.py` in is busy running this page, so leave it open. Open a second terminal at the top of the course folder for the lessons' commands. Check it all works:

```bash
cd week01_graphs_without_llm/day1_first_graph
uv run demos/hello_graph.py
```

You should see:

```
{'name': 'Ada', 'greeting': 'Hello, Ada!'}
```

If you do, you're ready. Each day's page shows its folder at the top, with a button that copies the `cd` command for it.

### 4. How this page works

Click a day on the left to read it, and **Next** at the bottom takes you to the next lesson. Once you've finished a page, click **Mark complete** at the bottom of it and it gets a tick in the list. Pages without a quiz also have a **done** button next to them in the list, which does the same. When every day in a week has a tick and each quiz is yellow or green, the week gets a tick too.

Each day's **quiz** button opens its quiz in the page, just like a lesson. Once you finish a quiz, the button changes colour to show how you did: green when you got every question right, yellow when you got more than 70% (a pass), and red for 70% or less. Pass a quiz and its day is marked complete for you. Retake it any time, and the colour follows your latest try. Your ticks, scores and the last page you read are kept in your browser, so they're still there next time.

The page comes from `browse.py`, a small web server on your own computer. Nothing leaves your machine, apart from fetching the libraries that draw the pages, so you need to be online. When you've finished for the day, press **Ctrl+C** in its terminal to stop it, and run `uv run browse.py` again next time.

### A note on quotes

When Python prints a string, a dict or a list, it uses single quotes, as in `{'name': 'Ada'}` above. That's just how Python displays values (it's called the value's *repr*). So that the code you write looks like the output you see, this course uses single quotes everywhere.

There are two exceptions you'll come across:

- Text that itself contains an apostrophe, like `"doesn't"`, uses double quotes, so you don't have to escape it.
- f-strings can use the same quote inside the braces, as in `f'Hello, {state['name']}!'`. Python has allowed this since version 3.12.

If you use the [ruff](https://docs.astral.sh/ruff/) formatter, `pyproject.toml` already tells it to use single quotes.

## How each day works

Every day of the course has its own folder, with everything you need for that day inside it:

```
week01_graphs_without_llm/
  day1_first_graph/
    README.md      the lesson. Start here.
    demos/         code the lesson asks you to run
    exercises/     your exercises. You edit these.
    tests/         the tests that check your exercises
    solutions/     reference answers
    quiz.html      a short quiz to finish the day. Opens in your browser.
```

At the start of each day, open a terminal in that day's folder. Every command in the lesson runs from there, and you never need to look in another day's folder.

## How you'll check your work: pytest

Every exercise comes with **tests**. A test is a small piece of Python that runs your code and checks the answer. You don't write the tests. They're already there, and they tell you whether your code does what the exercise asked.

The tool that runs them is called **pytest**. It finds every file named `test_*.py`, runs every function in them whose name starts with `test_`, and reports which ones passed and which failed.

Here's a real test from day 1:

```python
def test_ex1_node_returns_greeting(load):
    exercise = load('ex1_welcome')
    assert exercise.welcome({'name': 'Ada'}) == {'greeting': 'Welcome to Grafholt, Ada!'}
```

It loads your exercise file (`exercises/ex1_welcome.py`), calls your `welcome` function with `{'name': 'Ada'}`, and `assert`s that the result is exactly `{'greeting': 'Welcome to Grafholt, Ada!'}`. If it is, the test passes. If not, it fails and shows you the difference.

### Running tests

From inside a day's folder:

```bash
uv run pytest            # every test for today
uv run pytest -k ex1     # only exercise 1
```

Run on its own, pytest looks in the current folder and every folder below it, so from a day's folder it only finds that day's tests. `-k` narrows it further: it means "only run tests whose name contains this". Each exercise tells you the exact command to use.

### Where to look for the result

pytest prints quite a lot, but the result is always on the **last line**, between rows of `=` signs. When everything you ran passed, it's green and looks like this:

```
======================= 2 passed, 7 deselected in 0.25s ========================
```

- `2 passed` means both tests you asked for passed.
- `7 deselected` means pytest skipped 7 other tests because of your `-k`. That's fine.
- `in 0.25s` is how long it took.

When something fails, the last line is red and says how many failed:

```
======================= 2 failed, 7 deselected in 0.25s ========================
```

Above that line, pytest shows the details for each failure, which the next section explains.

**Before you start an exercise, its tests fail.** That's normal. Your job is to make them pass.

### Reading a failure

Say you write `'Welcome to Grafholt Ada'` and forget the comma and exclamation mark. pytest prints something like this:

```
FAILED tests/test_exercises.py::test_ex1_node_returns_greeting

>       assert exercise.welcome({'name': 'Ada'}) == {'greeting': 'Welcome to Grafholt, Ada!'}
E       AssertionError: assert {'greeting': ...llowmere Ada'} == {'greeting': ...owmere, Ada!'}
E         Differing items:
E         {'greeting': 'Welcome to Grafholt Ada'} != {'greeting': 'Welcome to Grafholt, Ada!'}
```

Read it from the top:

- `FAILED ...::test_ex1_node_returns_greeting` tells you which test failed.
- The `>` line is the check that failed.
- The `E` lines explain why. Under "Differing items", the left side is what **your code** returned and the right side is what was **expected**.

When you've fixed it, run the same command again. The last line turns green and says `2 passed`.

If your code crashes instead of returning the wrong answer, you'll see the error (for example `KeyError: 'name'`) and the line in your file where it happened.

### Peeking at the answers

Every exercise has a reference solution in the day's `solutions/` folder. You can also run the day's tests against the solutions instead of your code:

```bash
uv run pytest --solutions
```

This should always pass, and it's a handy check that your setup is working. Try every exercise properly before you look at a solution. Getting stuck for ten minutes and then working it out is where most of the learning happens.

## The journey

You don't need to remember this. It's here so you know where you're heading.

**Part 1: The basics (weeks 1 to 5)**
How LangGraph works, then adding an AI. Your hero gets created, explores a map, and gets an AI narrator and a game master who can roll dice.

**Part 2: Making it feel alive (weeks 6 to 9)**
Saving and rewinding games, the game pausing to ask you what to do, characters who remember you, and narration that types itself out live.

**Part 3: Launch and grow up (weeks 10 to 16)**
Grafholt goes live. You give it a rules expert, split it into clean parts, add a team of AI characters, make it survive failures, measure how well the AI behaves, and deploy it.

**Expert challenges**
Three open-ended projects of the kind you'd build at work: a research agent, an incident investigator, and a document processing pipeline. Pick two. They're in [expert_challenges](expert_challenges/README.md).

If you're curious about the details, [COURSE_PLAN.md](COURSE_PLAN.md) has the full outline. You don't need to read it.

## When you get stuck

1. Read the error from the top, as above. Most of the time it tells you exactly what's wrong.
2. Add a `print()` in your node and run the exercise file directly, for example `uv run exercises/ex1_welcome.py`.
3. Re-read the "Learn" section just before the exercise. The answer is almost always in there.
4. Look at the solution, then close it and write your own version without looking.

## Ready?

Open [week01_graphs_without_llm/README.md](week01_graphs_without_llm/README.md) and start day 1.
