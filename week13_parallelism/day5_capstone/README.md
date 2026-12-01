# Day 5 capstone: the nightly report

**Today:** every game played yesterday is reviewed at the same time, and the studio gets one report: where players got stuck, the bugs they hit, and the rule questions the rules expert couldn't answer.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week13_parallelism/day5_capstone
```

Grafholt has been live since week 10, and players are finding their way around it. Some escape. Some get lost in the Hedge Maze, or stand at the locked door in the Crypt, or ask the rules expert things the rulebook never says. Nobody at the studio has time to read every game. So every night, a graph reads them all, and writes a report like this:

```
Reviewing 10 sessions, 3 at a time.

# Nightly report

10 sessions, 68 turns. 6 escaped, 1 fell, 3 quit.

## Where players got stuck

- the Hedge Maze (2 players)
  - bramble: repeatedly going north and failing to exit
  - juno_b: repeatedly going north without progress
- the Crypt (1 player)
  - cora_plays: to open the locked door without the rusty key
- the North Gate (1 player)
  - hana_r: repeating help commands
- the Old Ruins (1 player)
  - devwalks: to find a rusty key
- the Whispering Wood (1 player)
  - elif: ask about fighting wolves

## Bugs

- devwalks: Gold went below zero.
- ivo: The rusty key was found a second time.

## Rule questions the expert couldn't answer

- "What's beyond the Watchtower?" (elif)
- "Can I fight the wolves in the wood?" (elif)
- "Is there a limit on how many save slots I can have?" (finnegan)
- "Can I carry two rusty keys?" (ivo)
- "How do I get through the Hedge Maze?" (juno_b)
```

That was `qwen3:8b`, and it took a few seconds. Your report will be worded differently. The counts at the top and the rule questions at the bottom come from code, so they're the same every time. The rest is the model's judgement, and it isn't perfect: here it found two real bugs and four players who really were stuck, but it also called devwalks and elif stuck when they weren't, and on other runs it missed the key found twice. Week 15 is about measuring how often a model gets judgements like these right.

## The big idea: map, then reduce in code

Yesterday's sessions are in **`grafholt/yesterday.json`**, ten games as the live servers would export them: the player, their hero, how it ended, and every turn, with what they typed, what the game said back, and where they were. On a real night there could be thousands.

```mermaid
graph TD
    START([START]) -.->|one Send for each session| review_session
    START -.->|no sessions| write_report
    review_session --> write_report
    write_report --> END([END])
```

| Part | What it does | Day |
|---|---|---|
| `route_sessions()` | sends each session to a reviewer, or goes straight to the report on a quiet night | 2 |
| `review_session` | a model reads one session: where the player got stuck, and any bugs | 2 |
| `unanswered()` | code finds the rule questions the expert couldn't answer | |
| `reviews` | each review is added by an `operator.add` reducer, safe for parallel writes | 1 |
| `write_report` | code groups and counts the reviews, and writes the report | 4 |
| `nightly()` | runs it all, a few sessions at a time | 3 |

Each session is a piece, as on day 4, and the reviewers read them at the same time. Two jobs in the report don't need a model at all, and code does them instead:

- **Finding unanswered questions.** When the rulebook has no answer, week 10's rules expert always starts its reply with the same words, `rules.DONT_KNOW`: "I don't know". Code can find those exactly, every time, for free.
- **Writing the report.** Grouping stuck players by room, counting endings and listing bugs is a job a model might get slightly wrong, and code never does. The model does what only a model can: read a game, and judge.

That's a habit worth keeping: use a model for judgement, and code for everything code can do.

Look at `REVIEW_PROMPT` and `SessionReview` too. A reviewer can only spot a broken rule if it knows the rule, so the prompt lists the rules that must always hold, like "gold never goes below zero". And `SessionReview` asks a yes or no for each one, instead of "list any bugs". When this week was tested, an open list came back two ways, both bad: empty, or full of rules that weren't broken at all. A yes or no for each rule made the model check every one, and code turns each yes into a line of the report, from `BUGS`. The prompt also says exactly what counts as stuck: the same thing tried three times or more. Without that, a model tends to call every pause "stuck".

A checklist like this only finds what's on it. That's a fair trade for a nightly report: it's the same check every night, so you can trust a change in the numbers.

`write_report` runs once, after every review, because every review takes one step, as on day 2. If a review ever grew a second step, day 3's `defer=True` would keep the report waiting for it.

## Where the code goes

Your code goes in a new file, **`grafholt/report.py`**, at the top of the repo. It's already there, with the prompt, the `SessionReview` schema, `transcript()` and `write_report()` done for you. You write the parts marked Step 1 to Step 4, and each one's instructions are in its docstring. `report.py` imports only `llm.py` and `rules.py`: it reads the game's sessions, and doesn't need the game itself.

## Step 1: questions with no answer

Write `unanswered()`: the questions from every turn whose reply starts with `DONT_KNOW`, in order. No model is needed.

```bash
uv run pytest -k step1
```

## Step 2: one session's review

Write `review_session()`, a node that a `Send` runs. Its input is one session, the dict the `Send` carries. It asks the model for a `SessionReview`, with structured output, as on day 2. If the reply doesn't fit, the session is marked as unread, and the night goes on. The rule questions from step 1 are added either way.

```bash
uv run pytest -k step2
```

## Step 3: every session at once

Write `route_sessions()`, which sends each session to `review_session`, and goes straight to `write_report` when there are none. Then `build_graph()`.

```bash
uv run pytest -k step3
```

## Step 4: run the night

Write `nightly()`, which runs the graph on a day's sessions, with `max_concurrency`, and returns the report. `AT_ONCE` is 3, gentle enough for a local model.

```bash
uv run pytest -k step4
```

When every test passes:

```bash
uv run pytest
```

## Read the report

From the top of the repo:

```bash
cd ../..
uv run -m grafholt.report
```

Read through `grafholt/yesterday.json` too, and see if you agree with the reviewer. Did it spot the hero whose gold went below zero, the key found twice, or the innkeeper who greeted a new hero as an old friend? Those are real bugs to fix, in a real studio.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **Your own sessions.** Every turn you've played is in your saves file, `grafholt_saves.sqlite`, one thread for each save slot. Use week 6's `get_state_history()` on each slot to build sessions in the same shape as `yesterday.json`, and report on your own games.
2. **Long sessions.** A session of five hundred turns is too long for one prompt. Cut long sessions into pieces with day 4's `make_pieces()`, send each piece with its session and index, and combine the reviews of one session before the report.
3. **What to fix first.** After `write_report`, add a node where a model reads the report and suggests the three changes that would help players most. Keep the counts from code, and fence the report as data.

## This week you learned

1. Several edges from one node fan out: those nodes run in the same step, at the same time. An edge from each into one node fans in.
2. A key written in parallel needs a reducer that gives the same result whatever the order of the writes.
3. `Send(node, input)` makes one branch for each thing in a list, decided at run time. Route straight on when the list is empty.
4. `defer=True` makes a node wait for every branch, and `max_concurrency` limits how many run at once.
5. Map-reduce over big inputs: split at natural breaks, read the pieces at once with an index, put them back in order, and collapse again in capped rounds.

**Next week:** reliability. The model provider goes down in the middle of a quest, and Grafholt carries on.
