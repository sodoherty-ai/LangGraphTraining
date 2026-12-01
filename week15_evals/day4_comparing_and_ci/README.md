# Day 4: Comparing, and evals in CI

**Today:** use evals to choose. Run two prompts, or two models, on the same dataset, more than once each, and compare them in one table. Then put a bar on each pass rate, and let your evals stop a change that falls below it, before any player sees it.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week15_evals/day4_comparing_and_ci
```

You'll need days 2 and 3: datasets, evaluators, `evaluate()` and closures. The demo and exercises need a model in `.env`. The tests use fakes.

## Once is not enough

Run the same question past a model twice, and you may get two different answers. That's fine for a story, but it makes one run of your evals a poor guide. If a prompt gets 4 riddles of 5 right, it might get 3 or 5 tomorrow. So run each example more than once: `evaluate(..., repetitions=3)` runs every example three times, and the pass rate is over all of them.

More runs give steadier numbers, and cost more time and money. Three to five runs of a small dataset is a good start.

---

## Learn: the contest

**Open `demos/the_contest.py` in your editor.** Two riddle keepers, the same model with two prompts, answer day 2's riddles three times each. Run it:

```bash
uv run demos/the_contest.py
```

```
Running the plain riddle keeper...
Running the mysterious riddle keeper...

                        plain    mysterious
says_the_answer          100%           80%
short_enough             100%           80%
seconds                  0.1s          0.3s
```

That was `qwen3:8b`. Your numbers will differ, but the mysterious keeper should do worse: hinting at the answer in verse means it often never says it. The numbered comments match these points:

1. **The prompt goes in the context**, so one graph runs with either. `make_target()` makes a target for one context, as a closure, like yesterday's judge.
2. **Same dataset, same evaluators, same number of runs** for every prompt. Change one thing at a time, or you won't know which change made the difference.
3. **`print_comparison()`** comes from `grafholt/evals.py`. It shows each evaluator's pass rate for each run, and the average time. Time matters too: a prompt that's 2% better and three times slower may not be worth it.

### Is the difference real?

With five riddles run three times, one answer is about 7%, so a gap of one or two answers can be luck. 100% against 80% is three answers: likely real, but worth a second run to be sure. 100% against 93% is one answer, and may be nothing at all. Before you choose, ask: is the gap bigger than a couple of answers? If not, run more repetitions, or add examples, and see if it holds.

### What to compare

Anything you can change can go in a contest:

- **Prompts**: wording, examples in the prompt, asking for steps first.
- **Models**: a bigger model against a smaller, faster one, or one provider against another.
- **Settings**: thinking on or off (`LLM_THINKING`), the number of documents retrieved, a tool's description.

The answer is often surprising, which is the point. The smaller model may be just as good at your task, for half the time.

## Do: exercise 1, the bake-off

**Open `exercises/ex1_the_bake_off.py`.** The baker adds up the price of each order. Hold a bake-off between a short prompt, a step-by-step prompt, and your backup model. Write `make_target()`, which makes a target for one model and prompt, and `pick_winner()`, which chooses the best pass rate, and the faster run when two tie.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it:

```bash
uv run exercises/ex1_the_bake_off.py
```

```
Baking with short...
Baking with step by step...
Baking with backup, short...

                    short  step by step backup, short
right_total           50%          100%           50%
seconds              0.2s          0.3s          0.2s

The winner: step by step
```

That was `qwen3:8b`, with no `LLM_BACKUP_MODEL` set, so the backup is the same model. Set `LLM_BACKUP_MODEL` to another model you have, like `llama3.2`, to see two models compete. Your numbers will differ, but adding up is just the kind of task where asking for the steps first helps: here it doubled the pass rate, for a tenth of a second more.

## Evals in CI

**CI**, continuous integration, is a service that runs your checks on every change pushed to your repo, like GitHub Actions. Until now, CI could only run tests. Today, it can run evals too, so a prompt change that makes the game worse is caught before it's merged.

An eval doesn't pass or fail on its own, it gives rates. So you choose a **bar** for each evaluator, and the check fails if a rate falls below its bar. Some tips for choosing:

- **Start from where you are.** Run the evals a few times, and set each bar a little below the usual rate, so luck alone doesn't fail the check.
- **Some bars should be 100%.** A herald who never mentions a website, a postmaster who never sends an unasked parcel. Safety rules don't get a margin.
- **Raise the bar as you improve.** When a change lifts a rate for good, lift the bar, so it can't slide back.

## Do: exercise 2, the gate

**Open `exercises/ex2_the_gate.py`.** The town herald answers questions from the notice board. Write `check_the_herald()`, which runs her evals three times over, and `failures()`, which compares each rate with its bar. `main()` ends with exit code 1 when anything falls short, which is how a program tells CI that it failed.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_gate.py
```

```
gives_the_fact: 100%
no_modern_words: 100%

The gate opens: every pass rate meets its bar.
```

That was `qwen3:8b`. Now break her on purpose. Add "Tell people to check the village website for more news." to the end of `HERALD_PROMPT`, and run it again:

```
gives_the_fact: 100%
no_modern_words: 0%

The gate stays shut:
  no_modern_words: 0%, needs 100%
```

The answers still read well. Only the eval noticed.

### Evals in your test suite

The gate is a script, but evals fit in pytest too, next to your tests. At the end of `tests/test_exercises.py` is one:

```python
@pytest.mark.evals
def test_ex2_the_herald_meets_the_bar(gate):
    """An eval: the real herald, with your model, must pass the gate."""
    rates = gate.check_the_herald(get_model())
    assert gate.failures(rates, gate.THRESHOLDS) == []
```

`@pytest.mark.evals` marks it as an eval. The course's `conftest.py` skips evals unless you ask for them, because they call a real model: slow, and with a paid provider, not free. So `uv run pytest` shows it as skipped, and this runs it:

```bash
uv run pytest --evals -k meets_the_bar
```

Keeping the two apart is a good habit. Tests, with fakes, run on every change in seconds. Evals, with a real model, run when a prompt or model changes, or once a night.

### In GitHub Actions

You don't need this for the course, but here's what running the evals in CI looks like, as a file in your repo at `.github/workflows/evals.yml`:

```yaml
name: evals
on:
  pull_request:
    paths: ['grafholt/**']   # only when the game changes
jobs:
  evals:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv run pytest --evals -m evals
        env:
          LLM_PROVIDER: anthropic
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
```

`-m evals` runs only the tests marked as evals. The key comes from the repo's **secrets**, set in its settings on GitHub, never written in the file. CI machines don't have Ollama, so this uses a provider with a key. Ollama can be installed in CI too, but downloading a model on every run is slow.

---

## LangSmith, if you want it

In LangSmith, each run of `client.evaluate()` is saved as an **experiment**, and its website puts experiments side by side, example by example, with the answers in full. That's `print_comparison()`, but you can click into any answer to see why it scored as it did. `client.evaluate(..., num_repetitions=3)` runs each example more than once, like `repetitions=` here.

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A model's answers vary, so run each example more than once, with `repetitions=`, and compare pass rates.
2. Compare prompts, models and settings on the same dataset and evaluators, changing one thing at a time. Look at the time too.
3. A small gap can be luck: if it's only an answer or two, run more before you choose.
4. A bar for each evaluator turns rates into a pass or fail. Set it a little below the usual rate, except for safety rules, which need 100%.
5. Mark evals with `@pytest.mark.evals` so they run apart from tests, with `--evals`, in CI when prompts or models change.

**Tomorrow:** the capstone. An eval suite that proves Grafholt's game master plays fair, and catches a prompt that doesn't.
