# Challenge A: Deep research agent

The town council of Grafholt has a question nobody can answer from memory: **why was the crypt beneath the hill sealed, and who paid for it?** The answer is somewhere in the town archives: a dozen old documents, from the clerks' chronicle to the ferry's toll rolls. Some are useful, some are not, a song gets the facts wrong, and two of them disagree.

Build an agent that researches questions like this one and writes a report a councillor can trust: every claim cites the documents it came from, disagreements are pointed out, and gaps are admitted.

## What it must do

1. **Plan, then ask.** Break the question into three to five smaller questions, and show the plan to a person before any research starts. They approve it, or send back their own list.
2. **Research in parallel.** One researcher per sub-question, all at once, with `Send`. Each one searches the library, chooses what's worth reading, reads it, and notes what the documents say, citing each claim.
3. **Reflect, and go back out.** When a round of research is done, look over everything found: what's still missing, and where sources disagree. Send researchers out again for any follow-up questions, for up to `max_rounds` rounds.
4. **Stay on budget.** Count the tokens you send and get back, with `kit.count_tokens()`. When less than `kit.WRAP_UP_SHARE` of `budget_tokens` is left, stop researching and write up what you have, saying the report stopped early.
5. **Cite only what was read.** Every claim in the report cites at least one document a researcher actually read. A claim that cites anything else is dropped, whatever the model wrote.
6. **Never crash on a bad reply.** If the model's answer doesn't fit the schema, carry on with something sensible. With no usable write-up, the findings themselves become the report.
7. **Measure it.** Write three evals in `evals.py`, and check your agent with a real model on `data/eval_questions.json`.

## The contract

The tests rely on these names, inputs and outputs. Everything else is yours.

**`starter/research.py`** has `build_graph(model, library, *, budget_tokens=20_000, max_rounds=2, checkpointer=None)`, which returns the compiled graph.

- It starts from `{'question': '...'}`.
- It first stops with an interrupt whose value is `{'plan': [the sub-questions]}`.
- It resumes with `Command(resume={'approved': True})`, or `Command(resume={'plan': [your own list]})`.
- It ends with a `kit.ResearchReport` in the state's `report` key.

It asks the model only for the kit's schemas: `Plan`, `ReadingList`, `Findings`, `Reflection` and `Draft`. Show the model each document's `doc_id`, so it can cite it.

**`starter/evals.py`** has three functions, each scoring from 0 to 1:

| Function | Scores |
|---|---|
| `citation_precision(report, library)` | The share of claims whose every source is a document that was read. A claim with no sources counts as wrong. A report with no claims scores 0. |
| `coverage(report, expected_points)` | The share of expected points made by some claim, or the summary. A point is a list of keywords that must all be in the same text, in any case. No points scores 1. |
| `accuracy(report, false_statements)` | The share of claims that make none of the false statements, each a list of keywords like a point. No claims scores 1. |

## The kit

`starter/kit.py` is done for you. Don't change it.

- `Library()`: the archives. `search(query)` gives the best matches, with a snippet each. `read(doc_id)` gives a whole document, and notes it in `.reads`.
- `count_tokens(text)` and `WRAP_UP_SHARE`, for the budget.
- The schemas you ask the model for, and `ResearchReport`, the final report.
- `to_markdown(report)`, to print a report with numbered sources.

The documents are in `data/library/`. Read a few: it helps to know what a good answer looks like.

## The tests

| Test | Checks |
|---|---|
| `test_the_plan_waits_for_approval` | The plan comes first, and no research starts until a person answers |
| `test_an_edited_plan_is_the_one_researched` | A person's own list replaces the model's |
| `test_researchers_read_what_they_chose` | Every sub-question is searched, chosen from and read |
| `test_researchers_work_in_parallel` | The researchers run side by side |
| `test_every_claim_cites_a_document_that_was_read` | No claim cites a document nobody read |
| `test_a_bad_draft_still_gives_a_report` | A useless write-up doesn't sink the report |
| `test_reflection_sends_researchers_back_out` | Follow-ups are researched, and disagreements reach the report |
| `test_reflection_stops_after_max_rounds` | The loop ends |
| `test_no_budget_still_gives_a_report` | With no budget, it writes up at once, and says so |
| `test_half_the_budget_does_less_research` | Less budget, less research |
| `test_citation_precision`, `test_coverage`, `test_accuracy` | Your evals |
| `test_the_agent_on_the_eval_questions` | With `--evals`: your agent, with a real model, on the eval questions |

The eval passes when every citation is good, coverage averages at least 0.5, and accuracy at least 0.9.

## Weeks to look back at

Week 7 (interrupts), week 10 (retrieval, and citing sources), week 13 (`Send` and map-reduce), week 14 (handling a bad model reply), week 15 (evals).

## Done?

When every test passes, and the eval does too, run it on a question of your own and read the report as a councillor would. Then compare your design with `solutions/research.py`.

If you want more: stream each researcher's progress as it works, let the person edit the plan a second time after the first round, or give the budget in money instead of tokens, with a price per token for your model.
