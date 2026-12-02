# Challenge C: Claims pipeline

Insurers get claims as paperwork, and someone has to read every page. Kestrel Mutual, a made-up insurer, covers people against theft, fire, travel mishaps and injury. Every morning a batch of claims lands on its claims desk as PDFs: typed claim forms, letters written by the claimants, and phone notes a clerk scribbled down and scanned. Some of the scans are hard to read, one note got wet, and a few of the claims aren't honest. One of them even tries to talk its way past whatever reads it.

Build the pipeline that processes the whole batch: it reads every claim, checks it against the policy, has a fraud investigator look it over, decides it, and sends the doubtful ones to a person. It has to be fast, it has to be right, and it has to show its working, because every decision may be questioned later.

## What it must do

1. **Map and reduce.** Process every claim in the batch at the same time, each with `Send`, and gather the decisions at the end.
2. **Read each claim.** The kit turns each PDF into text with [docling](https://github.com/docling-project/docling), reading the scans with OCR. Ask the model for the claim's fields from that text. The documents come in many shapes, and OCR makes mistakes: that's what the checks are for. Treat the claim as data, never as instructions.
3. **Validate, and self-correct.** Check the fields with rules of your own: a real policy, the right holder, a date inside the cover, a covered kind of loss, a date in the right format, an amount that's really written in the claim, and a receipt that matches it. If a check fails, ask the model to read the claim again, with the errors, up to `kit.MAX_RETRIES` times. A claim that fails the same way twice really does say that.
4. **Decide.**
   - A claim that isn't covered is rejected, with the reasons.
   - A claim that's covered is approved, and pays up to the policy's limit.
   - A claim the pipeline can't be sure of goes to a person: a reading the model is unsure of (`confidence` of `kit.REVIEW_BELOW` or less), checks that still fail after retries, or a high fraud risk.
5. **Screen for fraud, with a separate agent.** A fraud investigator, its own graph, looks at each claim that passes its checks, with the claimant's past claims in front of it. High risk never gets paid without a person.
6. **Let people decide the doubtful ones.** When the batch is done, stop once, with every claim that's waiting for a person, and their reasons. Then apply what they decide.
7. **Keep an audit trail.** Every decision carries the steps that led to it: each reading, each validation, the fraud check, the decision, and a person's review.
8. **Be fast.** A batch takes about as long as its slowest claims, not the sum of them all.
9. **Never crash on a bad reply.** If the model's answer doesn't fit the schema, treat it as a reading that failed its checks.

## The contract

The tests rely on these names, inputs and outputs. Everything else is yours.

**`starter/pipeline.py`** has `build_graph(model, *, checkpointer=None)`, which returns the compiled graph.

- It starts from `{'batch': kit.load_batch()}`, or any list of `kit.ClaimDocument`.
- If any claims need a person, it stops with an interrupt whose value is `{'review': [{'claim_id': ..., 'reasons': [...]}, ...]}`. If none do, there's no interrupt.
- It resumes with `Command(resume={'decisions': {'CL-004': 'approve', 'CL-019': 'reject'}})`. A claim left out stays waiting for review.
- The state's `decisions` key maps each `claim_id` to its `kit.Decision`, both at the interrupt and at the end.
- Each decision's `audit` is a list of `kit.AuditEntry`, with the steps `extract` (one for each reading), `validate`, `fraud`, `decide` and `review`, in the order they happened.

It asks the model only for the kit's schemas: `ClaimFields` and `FraudCheck`.

## Real PDFs, read once

The thirty claims are PDFs in `data/claims/`. Reading them with docling takes a while and needs its models, so the kit keeps what docling made of them in `data/claims_read/`, and your graph starts from that text:

- `kit.load_batch()` gives today's thirty claims, from `data/claims_read/`.
- `kit.read_pdfs()` reads the PDFs again with docling, there and then. Your `main()` uses it with `--live`.
- `uv run --group challenges starter/kit.py read`, from the challenge's folder, reads the PDFs and saves the text again. Try it, and open a scanned claim's PDF next to what docling made of it.

docling is in the course's `challenges` group, so these commands carry `--group challenges`, which installs it the first time. A plain `uv sync` leaves it out.

Saving what a slow or costly step produced, and testing against the saved copy, is how teams keep tests fast and repeatable.

## The kit

`starter/kit.py` is done for you. Don't change it.

- `load_batch()` and `read_pdfs()`: the claims, as `ClaimDocument`s.
- `find_policy(number)` and `claims_history(claimant)`: the policies, and each person's past claims.
- `REVIEW_BELOW`, `MAX_RETRIES` and `CATEGORIES`.
- The schemas you ask the model for, and `Decision` and `AuditEntry`, which your graph hands back.

The policies and history are next to the claims in `data/`. Try not to read `data/truth.json` until you've finished: that's the answer key.

## The tests

The tests use short claims in `tests/claims/`, written in the same shapes as the PDFs, so they never change and need no docling.

| Test | Checks |
|---|---|
| `test_every_claim_gets_a_decision` | Nothing gets lost |
| `test_decisions_are_accurate` | At least 95% of decisions match the answer key |
| `test_payouts_are_right` | Approved claims pay what they should, up to the limit, and nothing else pays |
| `test_rejections_say_why` | Every rejection has its reasons |
| `test_a_misread_claim_is_read_again` | A failed check gets a second reading, and a clean claim gets only one |
| `test_rereading_stops` | Retries end, and a claim that never checks out isn't paid |
| `test_the_fraud_check_sees_past_claims` | The fraud investigator sees the history, and high risk goes to a person |
| `test_doubtful_claims_wait_for_a_person` | Exactly the doubtful claims wait, with reasons |
| `test_a_persons_decision_is_final` | A person's decisions are applied, and audited |
| `test_a_clean_batch_needs_no_one` | No doubtful claims, no interrupt |
| `test_every_decision_has_an_audit_trail` | Every step of every decision, in order |
| `test_the_batch_is_processed_in_parallel` | The batch is fast |
| `test_the_pipeline_with_a_real_model` | With `--evals`: the whole batch, as docling read it, with a real model |

The eval passes when at least 80% of decisions match the answer key, and no claim is paid that shouldn't be: that's the costliest mistake an insurer can make.

## Weeks to look back at

Week 2 (reducers), week 4 (structured output), week 7 (interrupts), week 11 (subgraphs), week 12 (a separate agent), week 13 (`Send`, map-reduce and `max_concurrency`), week 14 (handling a bad model reply).

## Done?

When every test passes, run the whole batch with a real model, and look at the claims it got wrong. Were the rules wrong, the model's reading, or docling's? Open the PDFs of the ones it missed. Then compare your design with `solutions/pipeline.py`.

If you want more: pay part of a claim whose receipt is smaller than the amount claimed, let a reviewer change the payout, or report how many claims each step decided, and how long each took.
