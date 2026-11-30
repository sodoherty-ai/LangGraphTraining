# Week 2: State in depth

Last week you learned the rules for how state flows, and one of them kept getting in the way: an update **replaces** the old value. This week you take control of that. You'll learn how to tell LangGraph exactly how each key's updates should combine, how to write the state as something stricter than a dict, and how to give a graph a clean public face.

Still no AI this week. Everything you learn here is what makes week 4's chat agents work, so it's worth getting solid now while the outputs are predictable.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Reducers](day1_reducers/README.md) | Fix last week's bag in one line, then fix a journal that repeats itself | 45 min |
| 2 | [Your own reducers](day2_custom_reducers/README.md) | Write two reducers, then a tiny echo bot | 50 min |
| 3 | [Typed state](day3_typed_state/README.md) | A dataclass hero with defaults, and a shop order that checks itself | 45 min |
| 4 | [Input, output and private state](day4_input_output_private/README.md) | Give a potion shop a public face, and keep a recipe secret | 45 min |
| 5 | [Capstone: inventory and adventure log](day5_capstone/README.md) | Build one turn of Lanternfell, then play it | 90 min |

## By the end of the week you'll be able to

- give a key a reducer, and know which keys need one
- write your own reducers, and test them like any other function
- choose between `TypedDict`, dataclass and Pydantic state
- give a graph input and output schemas, and pass private state between nodes
- recognise `MessagesState` and `add_messages` when you meet them in week 4

## Before you start

You should have finished [week 1](../week01_graphs_without_llm/README.md), including the capstone, because this week's capstone builds on your hero creator.

Check everything works from the top of the repo:

```bash
uv run pytest week02_state_in_depth --solutions
```

The last line of the output should say `79 passed`. Then start with [day 1](day1_reducers/README.md).

Each day's folder has the same layout as last week: a `README.md` lesson, `demos/`, `exercises/`, `tests/`, `solutions/` and a `quiz.html`. Open a terminal in the day's folder and work from there.
