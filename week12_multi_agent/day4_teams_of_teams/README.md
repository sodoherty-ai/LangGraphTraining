# Day 4: Teams of teams

**Today:** put whole teams under a supervisor, and decide what each agent gets to see.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week12_multi_agent/day4_teams_of_teams
```

You'll need day 1's supervisor, and week 11's day 2: a subgraph with a state of its own, called from a node that translates in and out. Today's demo needs a model in `.env`. The tests use fakes.

## Everyone hears everything

So far, every agent has shared one list of messages. Yesterday's tailor's shop kept a dozen messages after three short turns, and every agent read every one of them, every time: the other agents' tool calls, their tool results, the lot.

That has three costs:

- **Money and time.** Every message an agent reads is part of its prompt, on every call.
- **Confusion.** The dyer doesn't need to see the tailor working out a price. A small model given a long, mixed-up conversation is more likely to answer the wrong part.
- **Size.** A big job, with many agents, would fill even a large model's context.

The fix is the same as in a real castle. The steward doesn't stand in the kitchen listening to the cooks. He gives the head cook a **brief**, "food for twelve tomorrow", and gets a **report** back. What the cooks say to each other stays in the kitchen.

In LangGraph, that's a **team**: a subgraph with its own state, so its messages are private, called from a node that translates, as in week 11. Put several teams under a supervisor, and you have a **hierarchy**: a team of teams.

---

## Learn: the castle

**Open `demos/the_castle.py` in your editor.** The lord wants a feast. The steward is a supervisor over two teams. The kitchen is a team of its own: a head cook, another supervisor, over a cook and a baker. The musicians are one agent. Run it:

```bash
uv run demos/the_castle.py
```

```
The lord: Prepare a feast for twelve guests tomorrow night, with music.

steward: kitchen, with the task: Roast meat and bake bread for twelve guests.
    head cook: cook
    head cook: baker
    head cook: done
  kitchen: 9 messages inside, one report out
steward: musicians, with the task: Book 4 players for 12 guests.
  musicians: 4 messages inside, one report out
steward: done

The steward saw 3 messages:
  the lord: Prepare a feast for twelve guests tomorrow night, with music.
  kitchen: I will roast 3 hams for 12 guests. I will bake 24 rolls for 12 guests.
  musicians: The lute, the drum, and the fiddle are booked for 12 guests.
```

Your run will be worded differently. The numbered comments match these points:

1. **The kitchen has its own state, `KitchenState`.** It's built just like day 1's guild hall, and it's a whole graph, so you could run and test it on its own. Its messages never reach the steward.
2. **The steward writes a brief.** Its `Choice` has a `task` as well as `next`: one sentence for the team it chose. That's the only thing the team hears from the castle. So the steward's prompt says what each team can do. Without that, it might ask the musicians to compose a new song, when all they can do is book the players, and get a confused report back.
3. **Each team is called from a node, `call_team`, that translates.** In: a new conversation, holding only the brief, as one `HumanMessage`. The team never sees the lord's words, or the other team's report.
4. **Out: only the report.** `report()` keeps what the team's agents said, and leaves out their tool calls and tool results. It goes back as one `AIMessage`, named after the team, so the steward can tell who reported. The lines that say "messages inside, one report out" show how much stayed inside each team.
5. **A team can be anything that takes messages in and gives messages out.** The kitchen is a supervisor with two agents. The musicians are one agent. `make_team_node()` treats them the same, and the steward can't tell the difference.

At the end, the steward has seen only a few messages: the lord's request and one report from each team. Without teams, it would have read every message the cook, the baker and the musicians wrote.

### What should each agent see?

There's no one right answer. It's a choice you make at each edge:

| Share | Good for | Costs |
|---|---|---|
| the whole conversation, as on days 1 to 3 | agents that need each other's words, like a conversation with a customer | prompts grow with every turn |
| a brief in, a report out, as today | a team doing one clear job | the team can't see anything you left out of the brief |
| a summary of the conversation | a long conversation, handed to an agent that needs the gist | a model call to write the summary, and details can be lost |

Start with as little as the agent needs, and add more if its answers show it's missing something. It's like week 8's memories: a short, chosen note beats a pile of everything.

## Do: exercise 1, the expedition

**Open `exercises/ex1_the_expedition.py`.** An expedition's leader hands the work to the scouts and the porters. Write `report()`, which keeps only what a team said, and `make_team_node()`, which sends a team its brief and brings back its report.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it, with your model:

```bash
uv run exercises/ex1_the_expedition.py
```

## Do: exercise 2, the summer fair

**Open `exercises/ex2_the_fair.py`.** The fair's organiser is over two teams: the games team, which is a supervisor and two judges, and the food team, which is one agent. Every part is done for you. Write `build_graph()`, which puts the teams under the organiser.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_fair.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. When every agent shares every message, prompts grow, cost more, and get harder for a model to follow.
2. A team is a subgraph with its own state, so its messages stay private. A supervisor over teams is a hierarchy: a team of teams.
3. A team is called from a node that translates: a brief goes in, and a report comes out.
4. A team can be one agent or a whole supervisor graph. The node that calls it treats them the same.
5. What to share is a choice at each edge: the whole conversation, a brief and a report, or a summary. Share as little as the agent needs.

**Tomorrow:** the capstone. The regulars at the Lantern Inn become agents, and you can talk to them in the middle of a game.
