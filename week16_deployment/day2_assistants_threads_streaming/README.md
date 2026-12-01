# Day 2: Assistants, threads and streaming

**Today:** the server's three building blocks, used the way a real game uses them. Assistants, to run one graph with different settings. A thread for every player, found again by its metadata. And streaming, so a player sees each step as it happens, instead of waiting for the end.
**Time:** about 40 minutes.

**Before you start:** open a terminal at the top of the repo, and go to this day's folder. Every command on this page runs from this folder. Today you'll use more than one terminal at a time. Each new terminal needs to be in this folder too, so whenever a step opens one, it shows this same `cd` again:

```bash
cd week16_deployment/day2_assistants_threads_streaming
```

You'll need yesterday's server and client, week 9's streaming, and week 12's context. The demo and exercises need a model in `.env`. The tests use fakes.

## Assistants

Yesterday, the server made an assistant for each graph, with the graph's name. An **assistant** is a graph plus its settings: the context from week 12. You can make as many as you like for one graph, each with its own settings, and clients choose one by its id:

```python
assistant = client.assistants.create('storyteller', context={'style': 'gloomy'}, name='gloomy')
client.runs.wait(thread_id, assistant['assistant_id'], input=...)
```

So one storyteller graph can have a cheerful voice and a gloomy one, or a fast model and a careful one, with no change to the code. The settings travel as JSON, so they must be plain values, like a style, or a model's name. Never a model object.

The server keeps assistants, like threads. Make one each time your program starts, and you'll soon have twenty with the same name. So look first, with `client.assistants.search(graph_id=..., name=...)`, and only make it if it isn't there.

## A thread for every player

A thread is one conversation's saves. In a game, that's one per player, or one per save slot. **Metadata** is a dict of labels you give a thread when you make it, like `{'player': 'Ada'}`. Later, `client.threads.search(metadata={'player': 'Ada'})` finds it again, so a player who comes back carries on where they left off.

## Streaming

`runs.wait()` returns only at the end. With a slow model, that's a long wait with nothing to see. `client.runs.stream()` sends each piece as it happens, like `graph.stream()` in week 9. Each piece is a `StreamPart`, with an `event`, saying what kind of piece it is, and its `data`. The **stream mode** chooses what's sent:

| Stream mode | You get | Like week 9's |
|---|---|---|
| `values` | the whole state, after each step | `stream_mode='values'` |
| `updates` | each node's update, as it finishes | `stream_mode='updates'` |
| `messages-tuple` | the model's reply, a few words at a time | `stream_mode='messages'` |

---

## Learn: the two voices

**Open `demos/storyteller.py` in your editor.** The storyteller plans a tale, then tells it, in the voice its context names. Start the server, in a terminal of its own. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day2_assistants_threads_streaming
uv run --directory demos langgraph dev --no-browser
```

**Open `demos/the_two_voices.py`.** Then leave the server running, and run it. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day2_assistants_threads_streaming
uv run demos/the_two_voices.py
```

```
Made a thread for Ada

The cheerful storyteller:
Made the cheerful assistant
  (plan done)
  (tell done)
In the quiet village of Grafholt, a clever goose steals the baker's pies each night, leaving behind only crumbs and a trail of mystery that leads the villagers on a quest to uncover the thief's secret. With giggles and curiosity, the children follow the path of the crumbs, hoping to catch the mischievous goose before the next moonrise. And just as the sun begins to set, a grand reveal unfolds—turns out the goose was just trying to help the baker make the most delicious pie ever!

The gloomy storyteller:
Made the gloomy assistant
  (plan done)
  (tell done)
In the hush of Grafholt, where shadows whispered secrets and the wind carried the scent of burnt bread, a clever goose wove through the night, snatching pies from the baker's oven with a grace that defied the laws of both nature and reason. The villagers, baffled by the thief’s cunning, banded together in a desperate hunt, their lanterns flickering like dying stars as they followed a trail of crumbs that led deeper into the heart of the forest. Yet, in their pursuit, they would uncover a truth far darker than a stolen pie—one that would bind them to the goose in a tale of betrayal, loyalty, and the price of hunger.

The last plot on Ada's thread: In the quiet village of Grafholt, a clever goose steals the baker's pies each night, leaving behind only crumbs and a trail of mystery that leads the villagers on a quest to outwit the feathered thief.
```

That was `qwen3:8b`. Your tales will differ. Run it again, and it finds Ada's thread and both assistants, instead of making new ones. The numbered comments match these points:

1. **The context is the assistant's settings.** It's a dataclass, as in week 12, but its values must travel as JSON: a style, not a model.
2. **Look for an assistant before making one.** `assistants.search()` with the graph and the name, and `assistants.create()` only if it finds nothing.
3. **Metadata finds a thread again.** `threads.create(metadata=...)` labels it, and `threads.search(metadata=...)` finds every thread with those labels, newest first.
4. **`runs.stream()`** yields each node's update as it finishes. With `stream_mode='updates'`, a part's `data` is a dict of the node's name and its update, like week 9's.
5. **A thread keeps the latest state.** Both assistants ran on Ada's thread, so it holds the gloomy run's plot now.

Stop the server with **Ctrl+C** when you're done.

### When a player doesn't wait

A player types a move, then another, before the first has finished. Now two runs want the same thread at once. That's called **double-texting**, and `multitask_strategy=` on a run says what the server does about it:

| Strategy | The second run |
|---|---|
| `enqueue` | waits until the first has finished, then runs. The default |
| `reject` | is refused, with an error |
| `interrupt` | stops the first, keeps what it did so far, and runs |
| `rollback` | stops the first, undoes it, and runs |

For a game, `enqueue` keeps every move, in order, and `reject` stops a player from sending moves faster than the game can play them. Pick it per run, like `client.runs.wait(..., multitask_strategy='reject')`.

## Do: exercise 1, the guest book

**Open `exercises/inn.py`**, which has two graphs, both done, and `exercises/langgraph.json`, which serves them. Stop the demo's server with **Ctrl+C**, if it's still going. Then start this one, in a terminal of its own. Open a new terminal at the top of the repo, and go to this day's folder:

```bash
cd week16_deployment/day2_assistants_threads_streaming
uv run --directory exercises langgraph dev --no-browser
```

**Open `exercises/ex1_the_guest_book.py`.** Every guest at the Prancing Goat gets their own thread, so the innkeeper knows how often they've come. Write `thread_for()`, which finds a guest's thread or makes it, and `visit()`, which runs the innkeeper on it.

```bash
uv run pytest -k ex1
```

The results appear in the terminal. The tests use a fake server, so they don't need yours. Then, with your server running:

```bash
uv run exercises/ex1_the_guest_book.py
```

```
Ada: Good evening! A room for the night, please.
The innkeeper is thinking...
Innkeeper: Welcome to the Prancing Goat! I'm glad to see you here in Grafholt—hope your stay is as comfortable as the tales we serve by the fire.

Brin: One mug of cider, if you please.
The innkeeper is thinking...
Innkeeper: Welcome to the Prancing Goat, stranger! Your cider will be with you in a moment—please make yourself comfortable.

Ada: Hello again! Is my old room free?
The innkeeper is thinking...
Innkeeper: Welcome back! I'm glad to see you again—your old room is indeed free, and I've kept it just as you left it.
```

That was `qwen3:8b`. Ada was welcomed back, because her second visit ran on her own thread. Run it again, and they're both regulars.

## Do: exercise 2, the bard's voices

**Open `exercises/ex2_the_bard.py`.** One bard graph, two voices. Write `assistant_for()`, which finds the bard's assistant by name or makes it, and `sing()`, which streams her song and shows each step as it finishes.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_bard.py
```

```
The merry bard:
  (find_rhyme done)
  (sing done)
Oh, the night the inn ran out of cider,
The barrels were bare and the taps were dry,
The patrons all groaned with a bitter sigh,
But laughter still danced 'neath the moonlit sky!

The mournful bard:
  (find_rhyme done)
  (sing done)
The night the inn ran out of cider,
The silence fell like winter's hand,
The laughter died, the fire grew dim,
And sorrow brewed in every man.
```

That was `qwen3:8b`. The server may log a warning that `durability` has no effect: the bard runs without a thread, so there's nothing to save, and you can ignore it. Stop the server with **Ctrl+C** when you're done.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. An assistant is a graph plus its settings, its context. One graph can have many, and the settings must be plain JSON values.
2. The server keeps assistants and threads, so search for them before you make them again.
3. Metadata labels a thread, so `threads.search(metadata=...)` finds a player's thread when they come back.
4. `runs.stream()` sends each step as it happens. Its stream mode chooses what: `values`, `updates` or `messages-tuple`.
5. `multitask_strategy` says what happens when a second run arrives while the first is running: `enqueue`, `reject`, `interrupt` or `rollback`.

**Tomorrow:** runs that carry on without you, runs on a schedule, and a run that stops to ask the player a question.
