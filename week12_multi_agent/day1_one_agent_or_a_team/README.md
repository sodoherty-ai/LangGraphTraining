# Day 1: One agent or a team

**Today:** split a job between several agents, with a supervisor that chooses who acts next, and learn when a team is worth it.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week12_multi_agent/day1_one_agent_or_a_team
```

You'll need week 5's agents, made with `create_agent()`, and week 4's structured output. Week 11's subgraphs help too: an agent made with `create_agent()` is a compiled graph, so it can be a node. Today's demo needs a model in `.env`. The tests use fakes.

## Why more than one agent?

Since week 5, Grafholt's agents have each worked alone: one model, one prompt, a handful of tools. That goes a long way. But as an agent gets more tools and more to do, its prompt grows, and it starts to mix things up. A cook who also keeps the books and guards the door does all three a little worse.

A **multi-agent system** splits the work between several agents. Each one has a short prompt of its own and only the tools for its job. This week is about the ways to join them up:

| Day | You'll learn |
|---|---|
| 1 | one agent or a team, and a supervisor that chooses who acts next |
| 2 | handoffs: an agent passes the conversation to another, with `Command` |
| 3 | swarm style: whoever spoke last keeps talking, across turns |
| 4 | teams of teams, and what each agent should see |
| 5 | the capstone: the regulars at the Lantern Inn, each an agent of their own |

A team isn't free, though. Every agent that takes part is at least one more model call, and someone has to decide who goes next. That's another call. So today starts with the question every multi-agent design should start with: **would one agent do?**

---

## Learn: the guild hall

**Open `demos/the_guild_hall.py` in your editor.** A traveller asks the adventurers' guild a question with two parts: how far is Millbrook, and what will supplies cost? The demo answers it twice. First one agent, with both tools. Then a team: the guild master is a **supervisor**, who never answers anyone herself. She only chooses who acts next: the cartographer, who knows the distances, or the quartermaster, who knows the prices. Run it:

```bash
uv run demos/the_guild_hall.py
```

```
The traveller asks: How far is it to Millbrook, and what will two torches and a rope cost?

One agent, with every tool:
  guild: Millbrook is 12 miles away. Two torches will cost 10 gold, and a rope will cost 8 gold.
Model calls: 2

A team, with a supervisor:
  guild master: cartographer
  cartographer: It is 12 miles to Millbrook.
  guild master: quartermaster
  quartermaster: Two torches and a rope will cost 18 gold.
  guild master: done
Model calls: 7
```

Your run will be worded differently, and may take a different number of calls. The numbered comments match these points:

1. **One agent with every tool** is week 5's `create_agent()`, nothing new. `name='guild'` labels the agent's messages, so you can tell who said what. Every agent this week has a name.
2. **The team's state** is `MessagesState`, the whole conversation, plus `next`, who the guild master chose, and `rounds`, how many times she has chosen.
3. **The supervisor is a node** that asks the model to choose, with week 4's structured output. `Choice` allows three answers: a worker's name, or `done`. With `include_raw=True`, a reply that doesn't fit gives `parsed` as `None`, and the guild master falls back to `done`. A bad reply ends the job instead of crashing it. Two more details matter:
   - She ends the prompt with a short message of her own, like `'Answered so far: cartographer. Who acts next?'`. Many models expect the last message to be the user's, not another agent's. And with many providers, a message's `name` never reaches the model, so she can't tell who has answered unless she's told in words. `who_answered()` lists them. Her prompt also says that a worker who has answered is done, so she doesn't send the same question twice.
   - When she chooses a worker, she adds a short handover message to the conversation: `'Cartographer, please answer your part.'` The worker reads it, and knows it's their turn.
4. **The router** goes where she chose, as in week 3. It also stops after `MAX_ROUNDS`, so a supervisor that never says `done` can't loop forever.
5. **Each worker is an agent**, added as a node, as on week 11's day 1. They share the team's `messages` key. Each has an edge back to the guild master, so she chooses again after every answer.

### So which is better?

Look at the model calls. For this question, the team made more than three times as many calls as the one agent, and took longer, for much the same answer. Two tools and a short prompt is easy for one agent. A team pays off when:

- **There are many tools.** One agent with thirty tools picks the wrong one more often than three agents with ten each.
- **The jobs need different instructions.** A careful bookkeeper and a cheerful storyteller want different prompts. One prompt that asks for both gets a muddle.
- **The parts should be kept apart.** Each agent can have its own model, its own tools, and its own tests, as week 11's subgraphs did.

If none of these is true, keep one agent. Start with one, and split it when it starts to struggle.

> **A word of warning.** A supervisor is a model too, and it can choose badly: the same worker twice, or `done` too early. Cap the rounds, fall back when the reply doesn't fit, and test the supervisor on its own, with fake replies, as today's tests do.

## Do: exercise 1, the harbour master

**Open `exercises/ex1_the_harbour_master.py`.** Ships ask the harbour at Saltmere about tides and berths. The harbour master is the supervisor, and she's done for you. Write the router, `route_from_harbour_master()`, and `build_graph()`, which makes the two workers and joins them up.

```bash
uv run pytest -k ex1
```

The results appear in the terminal: a green dot for each test that passes, and the details of any that fail. Then run it, with your model:

```bash
uv run exercises/ex1_the_harbour_master.py
```

## Do: exercise 2, the newsroom

**Open `exercises/ex2_the_newsroom.py`.** The Grafholt Gazette's editor chooses who writes next: the reporter or the weather writer. This time you write the supervisor, `make_editor()`, with its fallback for a bad reply.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_newsroom.py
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

1. A multi-agent system splits a job between agents, each with its own prompt and tools.
2. A team costs more model calls and more time than one agent. Use one when there are many tools, jobs that need different instructions, or parts to keep apart. Otherwise, keep one agent.
3. A supervisor is a node that chooses who acts next, with structured output. It falls back to `done` when the reply doesn't fit.
4. Workers are agents added as nodes, with an edge back to the supervisor. A router caps the rounds.
5. `name=` on `create_agent()` labels each agent's messages.

**Tomorrow:** no supervisor. The agents pass the conversation to each other, with handoffs.
