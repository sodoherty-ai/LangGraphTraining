# Day 4: Checking answers and citations

**Today:** a graph that checks its own answer before anyone sees it: the citations by code, the facts by the model. An answer that fails gets one more try, then the graph says "I don't know".
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week10_retrieval_rag/day4_checking_answers
```

You'll need day 2's numbered sources and `cited_numbers()`, day 3's grading with structured output, and week 3's path maps (the dict at the end of `add_conditional_edges()`). Your `.env` needs a chat model for the demo.

## Right documents, wrong answer

Day 3 made sure the documents help. The model can still get it wrong with the right documents in front of it: add a fact that isn't there, mix two up, or cite `[3]` when there were two sources. A model inventing facts like this is called **hallucinating**. Today's graph checks the answer, in two ways:

| Check | Done by | Catches |
|---|---|---|
| **citations** | your code | no citations, or a `[n]` with no source `n` |
| **facts** | the model, with structured output | a fact that isn't in the sources, or is different there |

Code goes first. It's free, instant, and never wrong, so there's no point paying for a model check of an answer that cites nothing. What code can't judge is meaning, so the model does that part.

```mermaid
graph TD
    START([START]) --> retrieve --> answer --> check
    check -->|passed| END([END])
    check -->|failed, a try left| answer
    check -->|failed twice| give_up --> END
```

One answer always passes: "I don't know". It's honest, it has nothing to cite, and it's what the prompt asked for when the sources don't cover the question.

---

## Learn: the fact checker

**Open `demos/the_fact_checker.py` in your editor.** The healer answers from the herbal, the town's book of plants. A wrong answer about herbs could make someone ill, so every answer is checked. Run it, and ask what helps a headache:

```bash
uv run demos/the_fact_checker.py
```

```
Ask the healer, like: what helps a headache?
Press Enter on an empty line to leave.

You ask: what helps a headache?
  Draft answer: Willow bark eases a headache. Chew a strip, or brew it as a tea [1].
  Check: every fact is in the sources
Healer: Willow bark eases a headache. Chew a strip, or brew it as a tea [1].
  [1] Herbal: Willow

You ask: can I eat moonpetal?
  Draft answer: No, you must never eat moonpetal as it brings on days of fever [1].
  Check: every fact is in the sources
Healer: No, you must never eat moonpetal as it brings on days of fever [1].
  [1] Herbal: Moonpetal

You ask: how do I cure a cold?
  Draft answer: I don't know.
  Citations: none needed
Healer: I don't know.
```

That was `qwen3:8b`. On this run, every draft passed first time. Ask a few more, and you may see one rejected and tried again. Each step prints as it happens, so you can see each draft and each check. The numbered comments match these points:

1. **On a second try**, `answer` adds what was wrong to the prompt: "Your last answer was rejected: ...". The model gets the reason, not just another go. `answers` counts the tries.
2. **`check_citations()`** is plain Python. It finds the numbers with `cited_numbers()` from day 2, and returns a list of problems: none cited, or numbers with no source. An empty list means it passed.
3. **The model check** uses a `Verdict` with `supported` and a `reason`, through `with_structured_output(Verdict, include_raw=True)`. The sources and the answer are both fenced: the answer came from a model, and the documents came from anywhere. A reply that isn't a `Verdict` counts as a failure, not a pass. When in doubt, don't show it.
4. **`route_after_check`** sends a passing answer to the end, a failing one back to `answer` once, and a second failure to `give_up`, whose answer is written by your code.
5. **`'done'` isn't a node.** The path map sends it straight to `END`. A router name that says what happened reads better in the graph than `END` does.

Asking the same model to check its own answer isn't perfect. It can miss its own mistakes. But it catches more than you'd think, because checking one answer against two sources is a much easier job than writing it. A real system often checks with a different model, or a bigger one.

## Do: exercise 1, the notary

**Open `exercises/ex1_the_notary.py`.** The notary signs only answers where every sentence names its deed. Write `check_citations()`, a stricter version of the demo's: every sentence must cite a source, and every source it cites must exist. It's plain Python, with no model.

`re.split(pattern, text)` splits text wherever the pattern matches. The docstring gives you a pattern that splits after `.`, `!` or `?` and the space after it, so each sentence keeps its full stop.

```bash
uv run pytest -k ex1
```

```bash
uv run exercises/ex1_the_notary.py
```

## Do: exercise 2, the magistrate

**Open `exercises/ex2_the_magistrate.py`.** A wrong answer about the law could land someone in the stocks. Write the `check` node, which runs the citation check and then the model's, and `route_after_check`, which decides whether to finish, try again, or give up.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_magistrate.py
```

Ask how long a traveller can stay, then ask something the laws don't cover, like the price of bread.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. The right documents don't guarantee the right answer: a model can still add or change facts.
2. Check citations with code first: it's free, instant, and never wrong. Skip the model check when code already found a problem.
3. Check facts with a model and a structured `Verdict`. A reply that isn't a verdict is a failure, not a pass.
4. Tell the model what was wrong when it tries again, and cap the tries.
5. "I don't know" is an answer that always passes. When the tries run out, your code writes it.

**Tomorrow:** the capstone. Lanternfell's players get a rules expert that answers from the rulebook, with citations, and won't make up rules.
