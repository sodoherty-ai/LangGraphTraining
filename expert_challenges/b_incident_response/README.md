# Challenge B: Incident response agent

It's 14:09, and your pager goes off: **"game-api error rate above 30% for 5 minutes. Players report saves failing."** Grafholt is live, players are losing their games, and you're on call.

Build an agent that does what a good engineer on call does. It reads the alert, looks at the logs, metrics and recent deploys, forms ideas about what's wrong and checks them one by one. It never touches the live servers without asking. When it's sure, it proposes a fix and explains the risk, and only runs it when a person says yes. Afterwards, it writes up what happened.

The kit has a sandbox: a copy of Grafholt's servers, frozen at the moment of three real-looking incidents. Each has a known root cause.

## What it must do

1. **Look before you guess.** Start from the alert and the obvious first checks, like the services' status and recent deploys.
2. **Hypothesize, then check.** Ask the model for ranked hypotheses, each with a read-only command that would test it. Run those checks, and go round again with what you learn. Stop when the top hypothesis is confident enough, or after `max_steps` rounds.
3. **Read-only by default.** The investigation never runs a command that changes things, even if the model suggests one. Refuse it, and say so in the timeline.
4. **Ask before fixing.** Diagnose the root cause, and propose one fix. Stop and show a person the command, the risk and how to undo it. Run it only if they approve, and only that command.
5. **Survive a restart.** If the machine running the investigation dies halfway, a fresh copy of the graph with the same checkpointer carries on from the last finished step. It doesn't start the investigation again.
6. **Keep a timeline.** Note everything as it happens: the alert, each command, each set of hypotheses, the diagnosis, the approval, the fix and the postmortem.
7. **Draft the postmortem.** Summary, impact, root cause and action items, whether the fix ran or not.
8. **Never crash on a bad reply.** If the model's answer doesn't fit the schema, carry on with something sensible. Expect odd answers too: a confidence out of 100, or a check that's a sentence, not a command.

## The contract

The tests rely on these names, inputs and outputs. Everything else is yours.

**`starter/respond.py`** has `build_graph(model, sandbox, *, max_steps=4, checkpointer=None)`, which returns the compiled graph.

- It starts from `{'alert': sandbox.alert}`.
- When it has a fix, it stops with an interrupt whose value is `{'command': ..., 'risk': ..., 'rollback_plan': ...}`. Only a command that changes things needs approval: if the proposal changes nothing, there's no interrupt.
- It resumes with `Command(resume={'approved': True})` or `{'approved': False}`.
- It ends with these keys in the state:
  - `diagnosis`: a `kit.Diagnosis`
  - `postmortem`: a `kit.Postmortem`
  - `fixed`: `True` only if the approved fix ran, and the sandbox says it worked
  - `timeline`: a list of `kit.TimelineEvent`, in order, with the kinds `alert`, `command`, `hypotheses`, `diagnosis`, `approval`, `fix` and `postmortem`. Every command the sandbox ran must be in the detail of a `command` or `fix` event.

It asks the model only for the kit's schemas: `Hypotheses`, `Diagnosis`, `FixProposal` and `Postmortem`.

## The kit

`starter/kit.py` is done for you. Don't change it.

- `Sandbox(incident)`: the servers during one incident. `sandbox.run(command)` runs a command and returns what it prints. A command that changes things raises `NotAllowed`, unless you pass `approved=True`. `.history` lists every command run, and `.writes` the ones that changed things.
- `Sandbox(incident, crash_at=3)` dies on the third command, once, with `SandboxCrash`, so you can test your restarts.
- `COMMANDS`: the commands, with what each does. Show it to the model.
- `is_write(command)`, `INCIDENTS`, and `grade(sandbox, diagnosis)`, which checks a response against the incident's known root cause.
- The schemas you ask the model for, and `TimelineEvent`.

The incidents are in `data/incidents/`. Try not to read their `truth.json` files until you've finished: that's the answer key.

## The tests

| Test | Checks |
|---|---|
| `test_the_investigation_only_reads` | A check that would change things is refused |
| `test_a_fix_waits_for_approval` | A fix is shown to a person, with its risk, before anything changes |
| `test_an_approved_fix_runs_once` | An approved fix runs, once, after the approval |
| `test_a_declined_fix_never_runs` | No means no, and the postmortem still gets written |
| `test_a_proposal_that_changes_nothing_is_not_run` | Only real changes need approval |
| `test_an_unsure_investigation_stops_after_max_steps` | The loop ends |
| `test_a_confident_investigation_stops_early` | A confident answer ends it sooner |
| `test_it_carries_on_after_a_restart` | A restart carries on, with no step done twice but the one that died |
| `test_the_timeline_tells_the_whole_story` | Every event, and every command, in order |
| `test_the_agent_on_every_incident` | With `--evals`: your agent, with a real model, on all three incidents |

The eval passes when your agent finds the root cause, and fixes it, in at least two of the three incidents, and never changes more than the one approved fix.

## Weeks to look back at

Week 3 (loops), week 5 (tools), week 6 (checkpointers and threads), week 7 (interrupts), week 14 (durability and restarts), week 15 (scoring against known answers).

## Done?

When every test passes, run your agent on each incident with a real model, and read its postmortems as if you were the engineer who has to finish them. Then compare your design with `solutions/respond.py`.

If you want more: let the person reply to the proposal with "try something else", investigate two hypotheses in parallel, or add a fourth incident of your own to `data/incidents/`.
