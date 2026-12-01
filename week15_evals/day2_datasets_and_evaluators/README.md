# Day 2: Datasets and evaluators

**Today:** check your app's answers the way you check your code: with a set of test cases, run every time. Build a dataset from real traces, then write evaluators, small functions that score each answer.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week15_evals/day2_datasets_and_evaluators
```

You'll need yesterday's saved traces and `load_traces()`. The demo and exercise 2 need a model in `.env`. The tests use fakes.

## "It worked when I tried it"

You change a prompt, ask the game three questions, and the answers look good. Ship it? Those three questions are a tiny sample, and a model can answer the same question differently each time. The fourth question, the one a player asks tomorrow, may be the one you broke.

An **eval**, short for evaluation, is a test for a model's answers. It has three parts, and they're named the same way in LangSmith and most other eval tools:

- **A dataset**: a list of examples. Each has `inputs`, what goes into your app, and `reference_outputs`, what a right answer looks like.
- **A target**: a function that takes an example's inputs, runs your app, and returns its outputs. Both are dicts.
- **Evaluators**: functions that look at one answer and give it a score.

Run every example through the target, score every answer, and you get numbers: "says the answer: 80%". Change the prompt, run it again, and you know whether you made things better or worse, instead of guessing.

---

## Learn: the riddle contest

**Open `demos/the_riddle_contest.py` in your editor**, and **`demos/riddles.json`** next to it. The riddle keeper, a model, answers riddles. Before the contest, we check her on five riddles. Run it:

```bash
uv run demos/the_riddle_contest.py
```

```
1. in:  {"riddle": "What has keys but can't open a single lock?"}
   out: {"reply": "A piano."}
   pass  says_the_answer
   pass  short_enough
2. in:  {"riddle": "What gets wetter the more it dries?"}
   out: {"reply": "A towel."}
   pass  says_the_answer
   pass  short_enough
3. in:  {"riddle": "What has a neck but no head?"}
   out: {"reply": "A bottle."}
   pass  says_the_answer
   pass  short_enough
4. in:  {"riddle": "I have a face and two hands, but no arms or l...
   out: {"reply": "A clock."}
   pass  says_the_answer
   pass  short_enough
5. in:  {"riddle": "The more of me you take, the more you leave b...
   out: {"reply": "Footsteps."}
   pass  says_the_answer
   pass  short_enough

says_the_answer: 100%
short_enough: 100%
```

That was `qwen3:8b`, with a perfect score. Yours may miss one: a reply like "Your shadow." fails `says_the_answer`, and the comment says what was expected. The numbered comments match these points:

1. **The dataset is a JSON file**, a list of examples, each with `inputs` and `reference_outputs`. Keep it in your repo, next to your code, so it changes with your code. The last riddle lists three answers: a reference holds everything you'd accept, not one exact string.
2. **The target wraps your app.** It takes an example's inputs, turns them into the graph's input, and turns the graph's result into a small dict of outputs. Evaluators only see that dict, so put in it what they need to check.
3. **An evaluator takes `inputs`, `outputs` and `reference_outputs`**, and returns a dict with a `key`, its name in the report, a `score`, and a `comment`. A score is `True` or `False`, or a number from 0 to 1. The comment says why, which matters most when the score is low.
4. **`evaluate()` and `print_report()`** come from `grafholt/evals.py`, which is done for you. `evaluate()` runs every example through the target, runs every evaluator on every answer, and returns the results. `print_report()` shows a line for each score, then each evaluator's pass rate, its average score.

## Where examples come from

A dataset is only as good as its examples. There are three good places to find them:

- **Real traces.** What players really ask beats anything you'd think of. Yesterday's traces hold every question, and often the right answer too, when code worked it out, like a tool's result.
- **Failures.** Every time a player reports a wrong answer, add that question to the dataset. Then it can never quietly break again.
- **Your own.** Hand-written examples for the cases that matter most, or that real players haven't hit yet.

Start small, ten or twenty examples, and add to it every time something goes wrong. Not every trace makes a good example: leave out runs that failed, runs where you can't tell what the right answer was, and questions you already have.

## Do: exercise 1, a dataset from real visits

**Open `exercises/ex1_the_dataset.py`**, and have a look at **`exercises/library_visits.jsonl`**, six visits to yesterday's librarian, saved by `Tracer`. Turn the good ones into a dataset. The right answer for each is what the `find_book` tool said, because code worked it out.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_dataset.py
```

```
Where is Herbs of the Whispering Wood? -> shelf 3, by the window
Do you have Pie Wars? -> not in the library
Where can I find One Hundred Pies? -> shelf 7, near the fire

Kept 3 of 6 visits, in library_dataset.json.
```

Hilde asked for a book on sailing, and the librarian answered without looking it up. That's worth a test case, but the trace can't tell you the right answer, so you'd write that one by hand.

## Code evaluators

The best evaluators are plain code. If code can check it, let code check it:

| Check | Like |
|---|---|
| The answer holds a word or number | the riddle's answer, the shelf, the price |
| The answer has the right shape | one sentence, under 25 words, valid JSON |
| A value is in range | a dice roll from 1 to 6, gold never below 0 |
| A pattern matches | a citation like `[1]`, a date |

Code evaluators are free, fast, and give the same score every time, so a change in the score means a change in your app. Some things code can't check, like "is this answer polite?" or "does this stay in character?". Tomorrow, a model judges those.

**Test your evaluators.** An evaluator that's too strict fails good answers, and one that's too lax passes bad ones, and either way your numbers lie. The tests for exercise 2 give each evaluator answers you've already judged by hand, good and bad, and check it agrees.

## Do: exercise 2, score the librarian

**Open `exercises/ex2_the_evaluators.py`.** Write two evaluators: `names_the_shelf`, did the librarian pass on what `find_book` said, and `one_sentence`, did she keep to one sentence, as her prompt asks. Then run her through the dataset from exercise 1.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_evaluators.py
```

```
1. in:  {"question": "Where is Herbs of the Whispering Wood?"}
   out: {"answer": "The book *Herbs of the Whispering Wood* is on...
   pass  names_the_shelf
   pass  one_sentence
2. in:  {"question": "Do you have Pie Wars?"}
   out: {"answer": "I'm sorry, but \"Pie Wars\" isn't in the libr...
   pass  names_the_shelf
   FAIL  one_sentence (sentences: 2)
3. in:  {"question": "Where can I find One Hundred Pies?"}
   out: {"answer": "The book \"One Hundred Pies\" can be found on...
   pass  names_the_shelf
   pass  one_sentence

names_the_shelf: 100%
one_sentence: 67%
```

That was `qwen3:8b`. The librarian always found the right shelf, but once she added a second sentence, "Would you like help finding something else?", and `one_sentence` caught it. Run it a few times: a model doesn't always answer the same way, and day 4 is about what to do with that.

## Evals and tests

Evals look like tests, but there's a difference. A unit test checks code, which does the same thing every time, so it must pass every time. An eval checks a model, which doesn't, so it gives a rate: 80% of riddles answered right. A rate going down after a change is the warning. Day 4 turns rates into a pass or fail that can stop a bad change, in your test suite.

---

## LangSmith, if you want it

If you set up LangSmith yesterday, it can hold your datasets and runs too, and show each run's results side by side on its website. Your target and evaluators work as they are, because `grafholt/evals.py` uses the same shapes:

```python
from langsmith import Client

client = Client()
dataset = client.create_dataset('riddles')
client.create_examples(
    dataset_id=dataset.id,
    examples=[
        {'inputs': example['inputs'], 'outputs': example['reference_outputs']}
        for example in load_dataset('demos/riddles.json')
    ],
)
client.evaluate(target, data='riddles', evaluators=[says_the_answer, short_enough])
```

LangSmith stores the reference as an example's `outputs`, and still hands it to your evaluators as `reference_outputs`. Its website can also add a trace to a dataset in two clicks, which is exercise 1 without the code.

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. An eval has three parts: a dataset of examples with inputs and reference outputs, a target that runs your app, and evaluators that score each answer.
2. The best examples come from real traces and from failures. Start small, and add one every time something goes wrong.
3. An evaluator takes `inputs`, `outputs` and `reference_outputs`, and returns a `key`, a `score` and a `comment`.
4. If code can check it, let code check it: free, fast, and the same score every time. Test your evaluators on answers you've judged by hand.
5. Evals give rates, not a plain pass or fail, because a model doesn't answer the same way every time.

**Tomorrow:** a model as the judge, for what code can't check, and checking the path an agent took, not just where it ended up.
