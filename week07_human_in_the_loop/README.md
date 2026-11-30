# Week 7: Human in the loop

So far a graph runs from start to end on its own, and does whatever its nodes decide. This week it learns to **stop and ask a person**: for a password, for a choice, or for a yes before something that can't be taken back. It uses last week's checkpointer to save where it stopped, so the answer can come a second later, or the next day.

By the end of the week, Lanternfell's game master asks you before you walk into a trap, and gives you real choices when the story needs them.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Pausing for a human](day1_pausing_for_a_human/README.md) | Ask every visitor's name at the gate, then sign for parcels all over town | 40 min |
| 2 | [Approve, edit or reject](day2_approve_edit_reject/README.md) | Approve a quartermaster's supplies, then edit the herald's announcements | 45 min |
| 3 | [Asking until it's right](day3_asking_until_its_right/README.md) | Haggle with a ferryman, then stop a merchant charging twice | 45 min |
| 4 | [Agents that ask first](day4_agents_that_ask_first/README.md) | Make a smith's agent ask before costly work, then step through a scout's moves | 45 min |
| 5 | [Capstone: the game asks you](day5_capstone/README.md) | Lanternfell asks before anything risky, and gives you choices | 1 hour |

## By the end of the week you'll be able to

- pause a graph with `interrupt()`, and carry on with `Command(resume=...)`
- find out which threads are waiting for an answer, and what they're asking
- let a person approve, edit or reject what a graph is about to do
- ask again until an answer makes sense, and keep side effects from happening twice
- make an agent's tools ask before acting, and use breakpoints to watch an agent step by step

## Before you start

You should have finished [week 6](../week06_persistence/README.md). This week's capstone builds on the week 6 save slots and the week 5 game master, so both capstones' tests should pass.

Days 1 to 3 don't use a model, so they run instantly and `.env` doesn't matter. Day 4 and the capstone use your model when you run the demos or play, as in week 5. The tests use fake models, as always.

There's nothing new to install this week. From the top of the repo, check everything works:

```bash
uv run pytest week07_human_in_the_loop --solutions
```

The last line of the output should say `49 passed`. Then start with [day 1](day1_pausing_for_a_human/README.md).
