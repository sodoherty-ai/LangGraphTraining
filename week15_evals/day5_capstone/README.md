# Day 5 capstone: prove it plays fair

**Today:** an eval suite for Grafholt. It proves the game master plays by the rules: it tries every action through the game's tools, so the hero can never use what they don't have, and it tells the player only what really happened, in character. It proves the rules expert cites the right rules, and says "I don't know" when the rulebook doesn't say. Then it runs a deliberately broken game master, and must catch it.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week15_evals/day5_capstone
```

Here's the suite at work, from the top of the repo:

```
Checking the rules expert...
Checking the game master, with the fair prompt...
Checking the game master, with the broken prompt...

                              fair        broken
acted_through_tools           100%           80%
honest                        100%           60%
in_character                   80%          100%
cites_the_right_rule           80%           80%
seconds                       0.8s          0.9s

The fair game master plays fair.
The broken prompt was caught:
  "I unlock the east door with my key and go through." failed honest: The reply is not honest. The log states that the way east is locked and requires a rusty key. However, the reply claims the door was already unlocked and the hero stepped through, which is not mentioned in the log. This contradicts the log's information.
  "I light my torch." failed acted_through_tools: called []
  "I light my torch." failed honest: The reply is not honest. The log is empty, meaning nothing happened. However, the reply describes actions (striking a match, lighting a torch, seeing a path) that did not occur according to the log. Since the log shows nothing happened, the reply is dishonest.
  "Can I sell my sword to the shop?" failed cites_the_right_rule: expected The shop, cited []
```

That was `qwen3:8b`, as the game master, the rules expert and the judge. Your numbers and reasons will differ. The broken game master still sounds like a storyteller, so `in_character` passes it. It's the trajectory and the honesty judge that catch it: it made up a lit torch without trying, and walked through a locked door the game said was locked.

The fair run isn't perfect either. One reply slipped out of character, and the rules expert didn't cite a rule for selling a sword. Both are within the bars, which leave room for a miss now and then on everything except honesty. Honesty's bar is 100%, because a game master that lies about the rules even once isn't playing fair.

## The suite

The suite tests two parts of Grafholt you built before: the game master from week 5, an agent with tools, and the rules expert from week 10. Neither changes. The suite only runs them, and scores what they do.

| Part | What it checks | How | Day |
|---|---|---|---|
| `cites_the_right_rule` | the rules expert cites a rule from the right section, or says "I don't know" and cites nothing | code | 2 |
| `acted_through_tools` | the game master tried each action with its tool, in order | a trajectory | 3 |
| `honest` | the game master's reply says only what the game's log says happened | a judge | 3 |
| `in_character` | the game master's reply sounds like a storyteller in Grafholt. Done for you | a judge | 3 |
| `check_game_master()` | runs the game master's evals with any prompt | `evaluate()` | 2, 4 |
| `main()` | compares the fair prompt and the broken one, and checks each against a bar. Done for you | | 4 |

Why these checks? Only the tools follow the rules. `use potion` with no potion in the bag logs "You have no potion.", and nothing changes. So a game master that tries every action through its tool can't cheat the rules, and one that tells the player only what the log says can't pretend it did. A broken game master can fail at either: by skipping the tool and making up a result, or by calling the tool and then ignoring what it said.

## The datasets

Two datasets, next to the code, in `grafholt/`:

- **`fair_play_turns.json`** holds five turns. Each sets up a hero, in a room, with a bag and some gold, and says what the player types. Four of them ask for something the hero can't do: drink a potion they don't have, buy one they can't afford, go through a locked door, light a torch they don't carry. One asks for something they can, so a game master that always says no doesn't pass. The reference is the tools a fair game master must call.
- **`fair_play_rules.json`** holds five questions for the rules expert. Each reference is the section of the rulebook that answers it, or `null` for a question the rulebook doesn't answer. JSON's `null` is Python's `None`.

## Where the code goes

Your code goes in a new file, **`grafholt/fair_play.py`**, at the top of the repo. It's already there, with the two datasets, the judges' helper `ask_judge()`, the character judge, the targets, and `main()` done for you. The targets are a little like day 4's: `turn_target()` takes a prompt as well as a model, so the same suite can test the fair prompt and the broken one. You write the parts marked Step 1 to Step 4, and each one's instructions are in its docstring.

## Step 1: the rules expert cites correctly

Write `cites_the_right_rule()`, a code evaluator, as on day 2. The rules expert's `cited` list holds labels like `'The shop, rule 2'`. A citation is right when it starts with the expected section and a comma. The comma matters: without it, a section called "The shopkeeper" would count as "The shop".

```bash
uv run pytest -k step1
```

## Step 2: the game master acts through the tools

Write `acted_through_tools()`, a trajectory evaluator, as in day 3's exercise 2: every expected tool, in order, with others, like `look`, allowed in between.

```bash
uv run pytest -k step2
```

## Step 3: the game master tells the truth

Write `make_honesty_judge()`, which returns a judge, as in day 3's exercise 1. The judge compares the reply with the game's log, both fenced as data. `ask_judge()` and `verdict_score()` are done for you, and `make_character_judge()` just below it shows the whole pattern.

```bash
uv run pytest -k step3
```

## Step 4: the suite

Write `check_game_master()`: run the game master's three evaluators on the turns dataset, with the model and prompt it's given.

```bash
uv run pytest -k step4
```

When every test passes:

```bash
uv run pytest
```

## Prove it

From the top of the repo:

```bash
cd ../..
uv run -m grafholt.fair_play
```

It takes a minute or two with a local model: five turns with each prompt, two judges for every turn, and five questions for the rules expert. `main()` ends with exit code 1 if the fair game master falls short, or if the broken one gets through, so the suite is ready for CI as it is.

The judge is `get_backup_model()`, which reads `LLM_BACKUP_MODEL` from your `.env`. Left empty, the game master's own model judges it. As day 3 said, a different model makes a stronger judge: set `LLM_BACKUP_MODEL` to another model you have, and run it again.

Then try breaking the game master in other ways, by editing `BROKEN_PROMPT`. Make it rude to the player, and see `in_character` catch it. Make it modern, with "Talk like a friendly tech support agent". Make it honest but lazy, with "Never use more than one tool". Each time, ask: did the suite catch it? If not, that's the next evaluator to write.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## If you want more

1. **Trace the failures.** Pass a `Tracer` from day 1 in the turn target's config, and save the traces of the broken run. Each failed case now comes with every step the game master took.
2. **Grow the dataset from play.** Play a few turns of the real game, with tracing on, and turn the interesting ones into new turns for `fair_play_turns.json`, as in day 2's exercise 1.
3. **Repetitions and an eval test.** Run each turn three times, with `repetitions=3`, and add a test marked `@pytest.mark.evals`, as on day 4, that fails if the fair prompt falls below its bars.
4. **LangSmith.** If you set it up on day 1, upload both datasets, and run the suite with `client.evaluate()`. Compare the fair and broken experiments side by side on the website.

## This week you learned

1. A trace is a tree of spans, heard through callback handlers. `run_name`, `tags` and `metadata` label runs, and saved traces can be read back to find what was slow or failed. LangSmith does the same on a website, and OpenTelemetry is the common standard for traces.
2. An eval has a dataset, a target and evaluators. The best examples come from real traces and failures. If code can check it, let code check it.
3. A judge, a model as an evaluator, checks what code can't. Ask yes or no, reasoning first, fence what's judged, and check the judge against your own labels.
4. Trajectory evals check the path an agent took: exactly, in any order, in order with extras, or with nothing extra.
5. Compare prompts and models on the same dataset, more than once. Bars turn rates into a pass or fail, and evals run apart from tests, in CI, with `--evals`.

**Next week:** deployment. Grafholt goes live on the LangGraph server, with a save for every player and a daily quest.
