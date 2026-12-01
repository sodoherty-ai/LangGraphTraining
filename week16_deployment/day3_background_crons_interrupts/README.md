# Day 3: Background runs, crons and interrupts

**Today:** runs that don't keep a client waiting. A background run carries on while your program does other work. A cron runs a graph on a schedule, every morning or every minute. And a run that stops with `interrupt()` waits on the server, as long as it takes, for the player's answer.
**Time:** about 40 minutes.

**Before you start:** open a terminal at the top of the repo, and go to this day's folder. Every command on this page runs from this folder. Today you'll use more than one terminal at a time. Each new terminal needs to be in this folder too, so whenever a step opens one, it shows this same `cd` again:

```bash
cd week16_deployment/day3_background_crons_interrupts
```

You'll need days 1 and 2, week 7's `interrupt()` and `Command`, and week 8's store. The demo needs a model in `.env`. The exercises and tests don't need one.

## Background runs

`runs.wait()` holds the client until the run is done. For a run that takes minutes, like the nightly report from week 13, that's no good: a web page can't hang for minutes, and the player may close it. A **background run** starts, and the client gets on with other things:

```python
run = client.runs.create(thread_id, 'chronicler', input=...)  # returns at once
client.runs.get(thread_id, run['run_id'])['status']  # 'pending', 'running', 'success'...
result = client.runs.join(thread_id, run['run_id'])  # wait for it, when you're ready
```

`create()` returns the run, not its result, with a `run_id` to find it by. Start a background run on a thread you made, so you can look it up by the thread's id. A run without a thread gets a thread of its own that's deleted when it's done, along with the run.

## Crons

A **cron** runs a graph on a schedule. The name comes from an old Unix program, and so does the way the schedule is written: five fields, for the minute, hour, day of the month, month and day of the week. A `*` means "every".

| Schedule | Runs |
|---|---|
| `* * * * *` | every minute |
| `0 5 * * *` | at 05:00 every day |
| `30 22 * * 5` | at 22:30 every Friday |
| `0 */6 * * *` | every six hours, on the hour |

```python
client.crons.create('bell', schedule='0 5 * * *', input={})
```

The times are in UTC unless you pass `timezone=`, like `timezone='Europe/Dublin'`. A cron without a thread makes a new thread for each run. `crons.create_for_thread()` runs it on one thread every time instead. The server keeps crons, like assistants, so search before you make one, or each start of your program adds another. `crons.delete(cron_id)` stops one.

## Interrupts over the API

`interrupt()` works on the server just as in week 7. The run stops, the server saves the thread, and the thread waits for an answer, for a second or for a week. The run's result holds the question, under `__interrupt__`:

```python
result = client.runs.wait(thread_id, 'shop', input={'item': 'lantern'})
result['__interrupt__'][0]['value']  # 'A lantern is 5 copper. Will you buy it?'
```

To answer, start another run on the same thread, with a command instead of input. It's week 7's `Command(resume=...)`, sent as a dict, because everything is JSON:

```python
client.runs.wait(thread_id, 'shop', command={'resume': 'yes'})
```

---

## Learn: the night shift

**Open `demos/night_shift.py` in your editor.** It has three graphs: a chronicler who writes slowly, a bell that counts its rings in the store, and a shop that asks before it sells. Start the server, in a terminal of its own. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day3_background_crons_interrupts
uv run --directory demos langgraph dev --no-browser
```

**Open `demos/the_night_shift.py`.** Then leave the server running, and run it. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day3_background_crons_interrupts
uv run demos/the_night_shift.py
```

```
The chronicler has started: pending
  ...the quill scratches on

The chronicle:
On this day, the bridge that had long stood in disrepair was restored, its timbers once more bearing the weight of travelers. A most peculiar event occurred when a lone goose, with an appetite beyond its station, pilfered three pies from the baker’s stall. And with the mill wheel once again in motion, the village stirred with the promise of renewed life and labor.

The bell will ring every minute, for five minutes.
It has not rung yet. Run this again in a minute.
```

That was `qwen3:8b`. Wait a minute or two, and run it again. After a new chronicle, the bell has been ringing without you:

```
The bell is already set to ring.
It has rung 2 times, last at 18:28:03.
```

The server may log a warning that `durability` has no effect, each time the bell rings. A cron without a thread has nothing to save, so you can ignore it.

The numbered comments match these points:

1. **The server gives every graph a store**, as `runtime.store`, like week 8's. A run can leave something there for the next run, or for a client.
2. **`interrupt()` works on the server** as it did in week 7.
3. **`runs.create()`** starts a background run on a thread, and returns at once, with the run's status `pending`.
4. **`runs.get()`** checks on it. Meanwhile, the program is free.
5. **`runs.join()`** waits for the run to finish, and returns its final state, like `runs.wait()`.
6. **`crons.create()`** sets the bell to ring every minute. `end_time=` stops it after five minutes, so it doesn't ring forever. `crons.search()` needs the assistant's id, not the graph's name, so the demo finds the bell's assistant first.
7. **`store.get_item()`** reads what the bell's runs left in the store, or returns `None` if there's nothing yet.

Now **open `demos/the_shopkeeper.py`**, and run it, with the server still running:

```bash
uv run demos/the_shopkeeper.py
```

```
The thread is waiting at: ['sell']
Shopkeeper: A lantern is 5 copper. Will you buy it? yes
Shopkeeper: Here is your lantern. Mind how you go!
```

8. **A run that hits `interrupt()` stops**, and its result holds the question under `__interrupt__`.
9. **The thread waits.** Its state's `next` shows the node that's waiting.
10. **`command={'resume': answer}`** answers it, with a second run on the same thread.

Stop the server with **Ctrl+C** when you're done.

## Do: exercise 1, the dawn bake

**Open `exercises/village.py`**, which has today's two graphs, done for you. Stop the demo's server with **Ctrl+C**, if it's still going. Then start this one, in a terminal of its own. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day3_background_crons_interrupts
uv run --directory exercises langgraph dev --no-browser
```

**Open `exercises/ex1_the_dawn_bake.py`.** The oven is slow, so it bakes in the background while the baker serves. And every day at five, a cron bakes a dozen loaves before she wakes. Write `bake_in_background()`, `schedule_dawn_bake()` and `loaves_on_shelf()`.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. The fake server can't wait until five in the morning, so the last test fires the cron at once, as the server would at dawn. Then, with your server running:

```bash
uv run exercises/ex1_the_dawn_bake.py
```

```
Loaves on the shelf: 0
The oven is baking. Serving customers meanwhile...
Four loaves baked in 3 seconds.
Loaves on the shelf: 4
The dawn bake is set: 01a232de-4035-79fa-aa71-400daa0ef9a1
```

Run it again, and there are more loaves on the shelf, and the same dawn bake. The store and the cron are both kept on the server.

## Do: exercise 2, the ferryman

**Open `exercises/ex2_the_ferryman.py`.** The ferryman takes no one across until they've agreed to the fare. Write `cross()`, which answers his question and resumes the run, and `waiting_question()`, which finds the question a thread is still waiting on.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_ferryman.py
```

```
Still waiting: The fare to the far bank is 2 copper. Will you pay it?

Ferryman: The fare to Ashby is 2 copper. Will you pay it? yes
Ferryman: Step aboard. We land at Ashby before the bell.
Still waiting: None
```

The first passenger wandered off without answering, so their thread still waits for an answer. It would wait for a week. That's how a game can ask a player something, and pick up where it left off when they come back.

Stop the server with **Ctrl+C** when you're done. The dev server keeps your dawn bake cron. It's harmless, but you can stop it with `client.crons.delete(cron_id)`, or by deleting the `.langgraph_api` folder in `exercises/` while the server isn't running.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A background run starts with `runs.create()` and returns at once. `runs.get()` checks on it, and `runs.join()` waits for its result.
2. A cron runs a graph on a schedule of five fields, in UTC unless you pass a time zone. The server keeps crons, so search before you make one.
3. Every graph on the server gets a store, so a run can leave something behind for clients and other runs.
4. A run that hits `interrupt()` stops, with the question under `__interrupt__`, and its thread waits as long as it takes.
5. Another run on the thread, with `command={'resume': answer}`, gives the answer.

**Tomorrow:** keys, so each player only sees their own saves, and your own server, in a container, with a real database.
