# Day 4: Long conversations

**Today:** what to do when one conversation gets too long: trimming what the model is sent, and summarising old messages away.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week08_long_term_memory/day4_long_conversations
```

Days 1 to 3 were about remembering more. Today is about remembering less. A thread keeps every message, and every turn the model is sent all of them. After a long chat that gets slow and costly, and in the end it won't fit: every model has a limit on how much it can read at once, called its **context window**. Small local models have small ones.

There are two fixes, and they work at different levels:

| | Trimming | Summarising |
|---|---|---|
| What changes | only the list sent to the model | the saved state |
| The thread | keeps every message | loses the old messages |
| What's lost | anything older is simply not sent | the detail, but a summary keeps the gist |
| Costs | nothing: no model call | one extra model call now and then |

The first demo needs no model. The second, and the exercises' programs, need your `.env`. The tests use fake models.

---

## Learn: trimming

**Open `demos/long_road.py` in your editor.** A guide and the player walk through Lanternfell, and the conversation gets longer every turn. The demo trims it in three ways, and shows what a model would be sent. Run it:

```bash
uv run demos/long_road.py
```

```
The whole walk has 11 messages.

The last 4 (4 messages):
  human  I see the Old Ruins ahead.
  ai     Careful: the stones are loose.
  human  Is there a way down into the Crypt?
  ai     Yes, but they say it is trapped.

With the system prompt, starting on a question (3 messages):
  system You are a guide walking with the player through Lanternfell.
  human  Is there a way down into the Crypt?
  ai     Yes, but they say it is trapped.

About 80 tokens (5 messages):
  system You are a guide walking with the player through Lanternfell.
  human  I see the Old Ruins ahead.
  ai     Careful: the stones are loose.
  human  Is there a way down into the Crypt?
  ai     Yes, but they say it is trapped.

The whole walk still has 11 messages.
```

The numbered comments match these points:

1. **`trim_messages()`** keeps one end of a list of messages, up to `max_tokens`. `strategy='last'` keeps the newest. It needs a `token_counter` to measure each message: `token_counter=len` counts each message as one, so `max_tokens` is just the number of messages.
2. **`include_system=True`** keeps the system prompt, and it counts towards the limit. **`start_on='human'`** drops anything before the first question that's left, so the model never starts with a reply to a question it can't see. That's why the second trim has 3 messages, not 4.
3. **A real limit is in tokens**, the pieces of words a model reads. `count_tokens_approximately` estimates them from the text, with no model needed.
4. **Trimming makes a new list.** The thread still holds every message, so nothing is lost. The model is just sent less.

## Do: exercise 1, the gossip with a short memory

**Open `exercises/ex1_the_short_memory.py`.** The village gossip only remembers the last few things said. Write `recent()`, which trims the conversation, and the `chat` node, which sends only that to the model.

```bash
uv run pytest -k ex1
```

Then chat with the gossip. Tell them your name, keep talking for a few turns, then ask if they remember it. The thread keeps growing, but the gossip forgets:

```bash
uv run exercises/ex1_the_short_memory.py
```

## Learn: summarising

Trimming forgets for good. Sometimes the old part matters: a name, a promise, where the story started. **Summarising** keeps the gist. When the thread gets long, the model writes a short summary of the old messages, the summary is saved in the state, and the old messages are removed. From then on, the summary goes into the system prompt.

**Open `demos/the_chronicle.py` in your editor.** Chat with the town chronicler about your journey, for five or six turns. Run it:

```bash
uv run demos/the_chronicle.py
```

```
Tell the chronicler about your journey: where you went, who you met.
Press Enter on an empty line to leave. The chronicle closes after 8 turns.

You say: I'm Ada. I left the North Gate this morning.
Chronicler: A fine start, Ada. Where did the road take you?
  (the thread now holds 2 messages)

You say: Into the Whispering Wood. I met a woodcutter called Bram.
Chronicler: Bram knows every path in that wood. Did he help you?
  (the thread now holds 4 messages)

You say: He gave me a rusty key, and made me promise to bring it back.
Chronicler: A promise made in the wood is not lightly broken.
  (the thread now holds 6 messages)

You say: Then I found the Old Ruins.
  (the chronicler writes up 6 old messages: Ada left the North Gate this morning and met Bram, a woodcutter, in the Whispering Wood. He gave her a rusty key, and she promised to bring it back.)
Chronicler: The Old Ruins! Few travellers get that far.
  (the thread now holds 2 messages)

You say: What did I promise Bram?
Chronicler: You promised to bring his rusty key back, Ada.
  (the thread now holds 4 messages)

You say:
```

Your chronicler's words will differ. The graph is `START -> reply`, then `route_after_reply` goes to `summarise` or `END`. The numbered comments match these points:

1. **The summary lives in the state**, in a `summary` key next to `messages`, so the checkpointer saves it on the thread.
2. **The summary goes into the system prompt**, fenced with `notes_block()` like day 3's memories, so the model still knows what the removed messages said, and treats it as notes, not instructions. In the run above, the promise was long gone from the thread, but not from the summary.
3. **The old summary goes into the new one**, so each summary covers everything from the start.
4. **`RemoveMessage(id=message.id)`** deletes a message from the state. `MessagesState`'s reducer, `add_messages`, understands it: return a list of them in `'messages'`, and those messages are gone. Every message gets an id when it's added, so you can always name the one to remove.

To clear every message at once, return `RemoveMessage(id=REMOVE_ALL_MESSAGES)`, from `langgraph.graph.message`, followed by any messages to keep.

Summarising has a cost: an extra model call, and some detail is lost for good. That's why it waits until the thread is long, and keeps the newest messages as they are.

## Do: exercise 2, the ship's log

**Open `exercises/ex2_the_ships_log.py`.** The ferry captain writes old messages up in the ship's log. Write `route_after_reply()`, the `write_log` node, and `build_graph()`.

```bash
uv run pytest -k ex2
```

Then take a crossing, and tell the captain about your travels. After four turns, watch the log appear and the thread shrink:

```bash
uv run exercises/ex2_the_ships_log.py
```

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. Every message on a thread is sent to the model each turn, and a model can only read so much: its context window.
2. `trim_messages()` keeps the newest messages up to a limit. `include_system=True` keeps the system prompt, and `start_on='human'` starts on a question.
3. Trimming only changes what the model is sent. The thread keeps everything.
4. Summarising saves the gist in the state, and `RemoveMessage(id=...)` deletes the old messages from it.
5. Put the summary in the system prompt, and fold each old summary into the next.

**Tomorrow:** the capstone. Lanternfell's innkeeper remembers you, even in a new save, and the game master never loses the plot.
