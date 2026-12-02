# Challenge A: Deep research agent

Research assistants are one of the most common things people build with LangGraph. Someone asks a question that no single page answers, and the agent plans the research, reads real sources, notices where they disagree, and writes a report with every claim linked to where it came from. Done badly, it invents facts and cites pages it never opened. Done well, it saves a person a day of reading.

Your agent researches **Wikipedia**, live over the internet. The first questions are about famous engineering failures, like **why the Tacoma Narrows Bridge tore itself apart in 1940**. That's a good test, because the popular answer, resonance, is not quite what engineers say, and the articles don't all tell it the same way. Once it works, ask it anything.

Build an agent whose reports a careful reader can trust: every claim cites the articles it came from, disagreements are pointed out, and gaps are admitted.

## What it must do

1. **Plan, then ask.** Break the question into three to five smaller questions, and show the plan to a person before any research starts. They approve it, or send back their own list.
2. **Research in parallel.** One researcher per sub-question, all at once, with `Send`. Each one searches the library, chooses what's worth reading, reads it, and notes what the articles say, citing each claim.
3. **Read only what matters.** Real articles are long, often longer than a small model's context. Send the model at most `kit.MAX_CHARS_PER_ARTICLE` characters from each article, chosen for the question (week 10 has ideas).
4. **Reflect, and go back out.** When a round of research is done, look over everything found: what's still missing, and where sources disagree. Send researchers out again for any follow-up questions, for up to `max_rounds` rounds.
5. **Stay on budget.** Count the tokens you send and get back, with `kit.count_tokens()`. When less than `kit.WRAP_UP_SHARE` of `budget_tokens` is left, stop researching and write up what you have, saying the report stopped early.
6. **Cite only what was read.** Every claim in the report cites at least one article a researcher actually read. A claim that cites anything else is dropped, whatever the model wrote.
7. **Survive the internet.** A search can time out, a page can fail to load, and a search engine wants keywords, not whole sentences. Carry on with what you could read, and never crash.
8. **Never crash on a bad reply.** If the model's answer doesn't fit the schema, carry on with something sensible. With no usable write-up, the findings themselves become the report.
9. **Measure it.** Write three evals in `evals.py`, and check your agent with a real model on `data/eval_questions.json`.

## Live, and offline

The kit has two libraries with the same methods, so your graph works with either:

- `kit.Wikipedia()` searches and reads the real Wikipedia. Use it when you run your agent. It makes one call at a time, and waits and tries again when Wikipedia says to slow down. Wikipedia asks every program to say how to reach whoever runs it, so put your email or web page in `WIKIPEDIA_CONTACT` in your `.env`.
- `kit.RecordedLibrary()` reads articles saved in `data/articles/`. It needs no internet and gives the same answers every time, so the tests and the evals use it.

Saving real responses and replaying them is how teams test anything that talks to the outside world. You can save your own: `uv run starter/kit.py "Some article" "Another article"` adds them to `data/articles/`. The data folder's [README](data/README.md) lists what's there, and the licence the articles come under.

## The contract

The tests rely on these names, inputs and outputs. Everything else is yours.

**`starter/research.py`** has `build_graph(model, library, *, budget_tokens=40_000, max_rounds=2, checkpointer=None)`, which returns the compiled graph.

- It starts from `{'question': '...'}`.
- It first stops with an interrupt whose value is `{'plan': [the sub-questions]}`.
- It resumes with `Command(resume={'approved': True})`, or `Command(resume={'plan': [your own list]})`.
- It ends with a `kit.ResearchReport` in the state's `report` key.

It asks the model only for the kit's schemas: `Plan`, `ReadingList`, `Findings`, `Reflection` and `Draft`. Show the model each article's `doc_id`, so it can cite it.

Its `main()` asks for a question, shows the plan, and prints the report with `kit.to_markdown(report, library)`. With `--offline`, it uses the saved articles.

**`starter/evals.py`** has three functions, each scoring from 0 to 1:

| Function | Scores |
|---|---|
| `citation_precision(report, library)` | The share of claims whose every source is an article that was read. A claim with no sources counts as wrong. A report with no claims scores 0. |
| `coverage(report, expected_points)` | The share of expected points made by some claim, or the summary. A point is a list of keywords that must all be in the same text, in any case. No points scores 1. |
| `accuracy(report, false_statements)` | The share of claims that make none of the false statements, each a list of keywords like a point. No claims scores 1. |

## The kit

`starter/kit.py` is done for you. Don't change it.

- `Wikipedia()` and `RecordedLibrary()`: `search(query)` gives the best matches, with a snippet each. `read(doc_id)` gives a whole article, and notes it in `.reads`. A `doc_id` is the article's title.
- `count_tokens(text)`, `WRAP_UP_SHARE` and `MAX_CHARS_PER_ARTICLE`, for the budget.
- The schemas you ask the model for, and `ResearchReport`, the final report.
- `to_markdown(report, library)`, to print a report with numbered sources and their web addresses.

## The tests

The tests use a handful of short articles in `tests/articles/`, written for them, so they never change.

| Test | Checks |
|---|---|
| `test_the_plan_waits_for_approval` | The plan comes first, and no research starts until a person answers |
| `test_an_edited_plan_is_the_one_researched` | A person's own list replaces the model's |
| `test_researchers_read_what_they_chose` | Every sub-question is searched, chosen from and read |
| `test_researchers_work_in_parallel` | The researchers run side by side |
| `test_every_claim_cites_a_document_that_was_read` | No claim cites an article nobody read |
| `test_a_bad_draft_still_gives_a_report` | A useless write-up doesn't sink the report |
| `test_a_failing_library_still_gives_a_report` | A failed search or read doesn't sink the research |
| `test_reflection_sends_researchers_back_out` | Follow-ups are researched, and disagreements reach the report |
| `test_reflection_stops_after_max_rounds` | The loop ends |
| `test_no_budget_still_gives_a_report` | With no budget, it writes up at once, and says so |
| `test_half_the_budget_does_less_research` | Less budget, less research |
| `test_citation_precision`, `test_coverage`, `test_accuracy` | Your evals |
| `test_the_agent_on_the_eval_questions` | With `--evals`: your agent, with a real model, on the saved articles |

The eval passes when every citation is good, coverage averages at least 0.5, and accuracy at least 0.9.

## Weeks to look back at

Week 7 (interrupts), week 10 (retrieval, and citing sources), week 13 (`Send` and map-reduce), week 14 (handling failures and bad replies), week 15 (evals).

## Done?

When every test passes, and the eval does too, run it live on a question you care about, and check its sources the way a sceptical reader would. Then compare your design with `solutions/research.py`.

If you want more: stream each researcher's progress as it works, add a second library (a web search API, or your own documents) and let the planner choose between them, or give the budget in money instead of tokens, with a price per token for your model.
