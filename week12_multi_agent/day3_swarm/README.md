# Day 3: Swarm style

**Today:** a conversation over many turns, between a person and a group of agents, where whoever spoke last keeps talking.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week12_multi_agent/day3_swarm
```

You'll need yesterday's handoff tools, week 3's routers, and week 6's checkpointers and threads. Today's demo needs a model in `.env`. The tests use fakes.

## The second question goes to the wrong desk

Yesterday's market served each customer once. Every visit started at the baker's stall. That's fine for one question, but a real conversation goes on. Say you ask the baker about cheese, and she sends you to the cheesemaker. You ask him a follow-up question. Who should answer it?

The cheesemaker, of course. You're standing at his stall now. But with a fixed `START -> baker` edge, the baker would get it, and might have to hand you over all over again: another model call, and a confused customer.

The fix has a name: **swarm style**. The graph remembers which agent is **active**, the one the person was last talking to, and every new turn starts there. Handoffs change who's active. There's no supervisor: the agents pass the person around between them, like a swarm.

It takes three small changes to yesterday's graph:

| Change | What it does |
|---|---|
| an `active` key in the state | remembers who the person is talking to |
| a handoff that also sets `active` | changes who that is |
| a router from `START`, and a checkpointer | starts each turn with the active agent, and keeps it between turns |

---

## Learn: the tailor's shop

**Open `demos/the_tailor.py` in your editor.** The tailor makes cloaks, and the dyer colours them. One customer says three things, one turn at a time. Run it:

```bash
uv run demos/the_tailor.py
```

```
Customer: I need a warm cloak for the winter road. What will it cost?
  tailor: A warm wool cloak will cost you 15 gold pieces. Would you like it dyed in any particular color?
  (active: tailor)

Customer: Lovely. Can it be dyed dark green?
  dyer: A dark green dye will cost you an additional 3 gold pieces. Would you like to proceed with the dyeing?
  (active: dyer)

Customer: And how long does the dye take to dry?
  dyer: The dye takes two days to dry once the cloak is dyed.
  (active: dyer)

Messages kept for this customer: 12
```

The second turn starts with the tailor, who hands the customer to the dyer. The third turn starts with the dyer straight away, because he's active. Your run will be worded differently. The numbered comments match these points:

1. **`ShopState`** is `MessagesState` plus `active`, the name of the agent the customer is talking to.
2. **The handoff sets `active`** as well as passing the messages, in the same update. The update goes to the parent graph, the shop, so `active` is a key of the shop's state. The agent itself never needs it.
3. **`route_to_active()`** is a router from `START`, as in week 3. It returns the active agent, or the tailor, for a customer who has no `active` yet. Its `Literal` return type lists both, so LangGraph can draw the graph.
4. **A checkpointer.** Without one, the shop would forget everything between turns, `active` included, as in week 6. Each customer is a thread.
5. **Only the new words go in.** The rest of the conversation comes from the save, and `add_messages` adds the new message on the end, as in week 6.

The count at the end is every message kept for this customer: their words, the agents' answers, and every tool call and result along the way. Every agent sees all of them, every turn. That's simple, but it grows. Tomorrow is about what each agent really needs to see.

### Swarm, handoffs or a supervisor?

Swarm style is yesterday's handoffs, made to last. Use it for a conversation that goes on, where the person should keep talking to whoever is helping them, like a shop, a help desk, or a group of characters. For a job that's done in one go, yesterday's fixed start is enough. And when someone should plan the whole job, use day 1's supervisor.

## Do: exercise 1, the library

**Open `exercises/ex1_the_library.py`.** The librarian finds books, and the archivist keeps the old maps. Write the handoff tool, which now sets `active`, and the router, `route_to_active()`.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. Then run it, with your model:

```bash
uv run exercises/ex1_the_library.py
```

## Do: exercise 2, the watch house

**Open `exercises/ex2_the_watch_house.py`.** The sergeant takes reports of trouble, and the captain hands out bounties. The agents and their handoffs are done for you. Write `build_graph()`, with the checkpointer, and `talk()`, which plays one turn for a visitor.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_watch_house.py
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

1. Swarm style keeps a conversation going between a person and a group of agents, with no supervisor.
2. An `active` key in the state remembers who the person is talking to. A handoff sets it, in the same update as its messages.
3. A router from `START` begins every turn with the active agent, with a default for a new conversation.
4. A checkpointer keeps the conversation and `active` between turns. Each person is a thread, and only their new words go in.
5. Every agent sees the whole conversation, which grows with every turn.

**Tomorrow:** teams of teams, and how to give each agent only what it needs.
