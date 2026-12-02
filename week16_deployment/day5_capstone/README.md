# Day 5 capstone: Grafholt goes live

**Today:** Grafholt moves onto the LangGraph server. Every player has a key, and saves only they can see. A cron posts a quest every morning, and the game pays the heroes who finish it. Every turn is recorded, so the keeper can run week 13's nightly report in the background. And a terminal client plays it all over the server's API.
**Time:** about 50 minutes.

**Before you start:** open a terminal at the top of the repo, and go to this day's folder. Every command on this page runs from this folder. Today you'll use more than one terminal at a time. Each new terminal needs to be in this folder too, so whenever a step opens one, it shows this same `cd` again:

```bash
cd week16_deployment/day5_capstone
```

Here's Grafholt live. Ada plays first:

```
$ uv run -m grafholt.online ada
Quest of the day: The elder asks you to bring back word from the Crypt. Reward: 10 gold.
Playing in slot one. Type quit to stop.

> go north
The game master is thinking...
You arrive in the Whispering Wood, where the trees are tall and ancient, their leaves whispering secrets in the wind. The air is cool and damp, and you can hear the soft rustle of unseen creatures moving through the underbrush.

> go east
The game master is thinking...
You arrive at the Old Ruins, where a rusty key lies on the ground. It seems like it might be useful for unlocking something ahead.

> go north
The game master is thinking...
You stagger forward, clutching your side where the wound has opened. The crypt's cold air bites at your skin, and you can hear the faint echo of dripping water somewhere in the distance. Your health is low, but you press on, determined to uncover what lies ahead. Quest complete! The elder pays you 10 gold.

> quit
```

Brin plays a turn of his own, in his own save. Then, when Ada comes back, she carries on where she left off:

```
$ uv run -m grafholt.online ada
Quest of the day: The elder asks you to bring back word from the Crypt. Reward: 10 gold.
Playing in slot one. Type quit to stop.

> look around
The game master is thinking...
You are in the Crypt, surrounded by ancient stone walls and the faint smell of decay. To your south and east, the darkness beckons, and you carry a potion and a rusty key. The shop nearby offers torches, ropes, and more potions for purchase.

> quit
```

And at the end of the day, the keeper runs the report:

```
$ uv run -m grafholt.online keeper report
The nightly report is running...
# Nightly report

2 sessions, 5 turns. 0 escaped, 0 fell, 2 quit.

## Where players got stuck

- Nowhere.

## Bugs

- None found.

## Rule questions the expert couldn't answer

- None.
```

That was `qwen3:8b`. Your quest, and your game's words, will differ. Each save is one session, so Ada's two visits to slot one count as one, and Brin's makes two.

## The plan

The game you built over fifteen weeks doesn't change. The server runs it, and three new graphs, all in `grafholt/server.py`, share what they know through the server's store:

```
daily_quest     (a cron, each morning)      ──writes──▶  ('quests',)    the day's quest
game            (each turn, on a save)      ──reads───▶  ('quests',)
                START -> play_turn -> check_quest -> record_session -> END
                                            ──writes──▶  ('sessions',)  every save's turns
nightly_report  (a background run)          ──reads───▶  ('sessions',)
```

| Part | What it does | Day |
|---|---|---|
| `langgraph.json` | at the top of the repo, serves the three graphs, with `.env` and the keys. Done for you | 1 |
| `grafholt/keys.py` | day 4's gatekeeper, and players may read the quests but nothing else in the store. Done for you | 4 |
| `play_turn()` | plays one turn with week 5's game master, starting a new game on a new save | 1 |
| `check_quest()` | pays the hero, once, for reaching the quest's room | 3 |
| `record_session()` | keeps the save's turns, and the session in the store, for the report | 3, 4 |
| `save_for()`, `play_online()` | the client: a save per slot, and a turn, with no double-texting | 2 |
| `schedule_daily_quest()`, `nightly_report()` | the client: the cron, and the background run | 3 |

Open `langgraph.json` and `grafholt/keys.py`, at the top of the repo, and have a look before you start.

## The keys

Add a third player to `PLAYER_KEYS` in your `.env`: the keeper, who runs the report. Choose your own keys if you like:

```
PLAYER_KEYS=ada:open-sesame,brin:hazelnut-tea,keeper:iron-lantern
```

## Step 1: play a turn

**Open `grafholt/server.py`**, at the top of the repo. Write `play_turn()`. It calls `get_model()` itself, because a model can't be sent to the server, as on day 1.

```bash
uv run pytest -k step1
```

## Step 2: the day's quest

Write `check_quest()`. It reads the day's quest from `runtime.store`, as on day 3, and pays the hero who reaches its room, once.

```bash
uv run pytest -k step2
```

## Step 3: record the session

Write `record_session()`. It keeps each turn, and puts the whole session in the store, shaped like week 13's `yesterday.json`, so the nightly report can read it. The server tells the graph who's playing, in its config: `config['configurable']['langgraph_auth_user_id']` is whoever `keys.py` said it was. So a player can't claim to be someone else, as they could if the client sent their name.

```bash
uv run pytest -k step3
```

## Step 4: a save slot, and a turn

**Open `grafholt/online.py`**, the terminal client. Write `save_for()`, which finds the player's save in a slot or makes it, and `play_online()`, which plays a turn, and turns away a second move sent before the first is done.

```bash
uv run pytest -k step4
```

## Step 5: the daily quest, and the nightly report

Write `schedule_daily_quest()`, which makes the cron once, and `nightly_report()`, which runs the report in the background.

```bash
uv run pytest -k step5
```

When every test passes:

```bash
uv run pytest
```

## Prove it

Start the server, in a terminal of its own. `langgraph.json` is at the top of the repo now, so the whole of Grafholt is served from there: `--directory ../..` tells `uv` to run it at the top of the repo. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day5_capstone
uv run --directory ../.. langgraph dev --no-browser
```

Leave the server running, and play as Ada. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day5_capstone
uv run -m grafholt.online ada
```

The first player of the day posts the quest, if the cron hasn't yet. Play towards it. Then, while Ada plays, play as Brin. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day5_capstone
uv run -m grafholt.online brin
```

Each has their own save, and neither can see the other's. Quit, and start again: you carry on where you left off. `uv run -m grafholt.online ada two` plays in a second slot. When you've both played a few turns, the keeper runs the report. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day5_capstone
uv run -m grafholt.online keeper report
```

It takes a minute or two with a local model, as on week 13: every session is reviewed by the model. The server may log a warning that `durability` has no effect, when the quest is posted: a run without a thread has nothing to save, so you can ignore it.

## Where next

This is as far as the course takes the server, but it's the start of the road for a real game:

- **Postgres.** `langgraph dev` keeps everything in memory. `langgraph up` runs the same `langgraph.json` on the LangGraph server, with Postgres, in containers, as on day 4. It needs a LangSmith API key, or a licence key. LangSmith Deployment runs it in LangChain's cloud.
- **A web page.** Week 9's page can call the server through the SDK's JavaScript client, `@langchain/langgraph-sdk`, with the same assistants, threads and runs.
- **Real sign-in.** `keys.py` checks a list of keys. A real game would check a token from a login service in `@auth.authenticate`, and keep the rest as it is.

## Quiz: check what stuck

A quiz on the whole week. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## This week you learned

1. `langgraph.json` serves your graphs, and `langgraph dev` runs the LangGraph server on your computer. The SDK's client runs them from any program.
2. Assistants are a graph plus its settings. A thread per player, found again by its metadata, keeps their saves. `runs.stream()` shows each step, and `multitask_strategy` handles double-texting.
3. Background runs carry on without the client, crons run on a schedule, and an interrupted thread waits for its answer as long as it takes.
4. `Auth` checks who's asking and what they may see. Secrets live in the environment, never in code or images.
5. Containers pack a server with everything it needs, and Postgres keeps its saves through any restart.

**Next:** [the expert challenges](../../expert_challenges/README.md). No lessons, just a brief, a kit and acceptance tests. Pick two.
