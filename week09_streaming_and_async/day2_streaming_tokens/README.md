# Day 2: Streaming a model's words

**Today:** a model's reply that types itself out, word by word, and picking out the words of one node when a graph has several model calls.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week09_streaming_and_async/day2_streaming_tokens
```

A model doesn't write its reply all at once. It writes it a piece at a time: a word, part of a word, a comma. These pieces are called **tokens**. Until now, `invoke()` waited for the last token before handing you anything. Today you see each one as it's written, which is why chat apps seem to type.

The model is back, so the demos need your `.env`, as in week 4. The tests use fake models, as always. A fake model streams too: it hands its reply over one word or space at a time.

---

## Learn: the reply, word by word

**Open `demos/the_storyteller.py` in your editor.** The old storyteller by the fire tells you a tale about whatever you ask. Run it, and watch the tale appear as it's written:

```bash
uv run demos/the_storyteller.py
```

```
Ask the storyteller for a tale, like: a tale about the wolf in the woods.
Press Enter on an empty line to leave.

You ask: a fox who wanted to be a knight
Storyteller: Ah, gather close, little seeker, and I’ll tell you of Brindle, the fox with russet fur and eyes like twilight. One crisp morning, he stood at the edge of the Whispering Woods, not hunting for berries or fleeing from hounds, but staring up at the polished oak gate of old Sir Rowan’s forgotten manor. "I wish," he murmured to the wind, "to wear steel, swear oaths, and ride with purpose—like the knights whose songs echo in the stones." He didn’t seek glory, only the quiet dignity of service, the weight of a true vow. So he began: he learned to shape leaves into crude gauntlets, carried stones as practice weights, and every dusk, he knelt and whispered his oath to the earth—not to kings, but to kindness, courage, and keeping promise. The knights, when they passed by, smiled and nodded; no armor gleamed for Brindle, but his heart wore its worth. And in Lanternfell, they say, foxes now sometimes sit at dawn, not hunting, but simply *being*—ready, quiet, true. That is the knight the fox became, not in steel, but in spirit.

You ask:
```

Your tale will be different, and you'll see it arrive a few words at a time. The waiting timer from week 4 disappears as soon as the first word arrives, because the words themselves now show the model is working. The numbered comments match these points:

1. **The node calls plain `invoke()`.** Nothing in it knows about streaming. When you stream the graph with `'messages'`, LangGraph asks the model to stream for you, and passes each piece on as it arrives. So any node you've written since week 4 can stream, unchanged.
2. **`stream_mode='messages'`** hands over each piece as a pair: `(chunk, metadata)`. The chunk is a piece of the message, and `chunk.text` is its text. Put all the pieces' text together, and you have the whole reply.
3. **`print(..., end='', flush=True)`** prints each piece on the same line, and shows it at once. Without `flush=True`, Python may hold the text back until the line ends, and the effect is lost.

## Do: exercise 1, the fortune teller

**Open `exercises/ex1_the_fortune_teller.py`.** Madame Vell likes to take her time. Write `foretell()`, a generator that yields her fortune piece by piece, as the model writes it.

```bash
uv run pytest -k ex1
```

Then ask her something:

```bash
uv run exercises/ex1_the_fortune_teller.py
```

## Learn: whose words are these?

**Open `demos/the_contest.py` in your editor.** A minstrel sings a verse, then a judge scores it. That's two model calls, in two nodes, and `'messages'` streams them both. Run it, and name a topic:

```bash
uv run demos/the_contest.py
```

```
Name a topic for the minstrel, like: the lantern festival.
Press Enter on an empty line to leave.

Topic: the lantern festival

[sing] 🎶
In the hush of evening, lanterns rise, soft and gold,
Through the frost‑kissed streets they dance and tell stories untold.
Families gather ’round where hope and light entwine,
The lantern festival glows, a night of peace and fine.

🎶
[judge] **Score: 8 / 10**
*Strong imagery (“lanterns rise, soft and gold”; “frost‑kissed streets”) and clear mood, but the phrasing (“glows, a night of peace and fine”) feels slightly vague/awkward; a tighter verb or more specific detail could elevate it.*

Topic:
```

The `[sing]` and `[judge]` labels are the demo's, printed whenever the words switch to another node. The model chose the 🎶 and the `**bold**` itself: small models often write Markdown, even in a terminal.

4. **`metadata['langgraph_node']`** names the node each piece came from. The demo prints the name whenever the speaker changes.

In a real app, you usually want only some of the words. The game master's player should see the story, not a summary written behind the scenes. So you check the node, and skip the rest. Two more things come through `'messages'` that you'll want to skip:

- **Empty pieces.** When a model calls a tool, the pieces carry the tool call, not text, so `chunk.text` is empty.
- **Messages that didn't come from a model.** If a node returns a message it made itself, like a `ToolMessage`, it's passed on too, in one piece. Checking the node usually takes care of these.

## Do: exercise 2, the herald

**Open `exercises/ex2_the_herald.py`.** The herald's graph has two model calls: one writes a headline, the other a proclamation. The crowd should hear the headline in one go, then the proclamation word by word. Write `proclaim()`, which uses yesterday's two-mode stream: `'updates'` for the finished headline, and `'messages'` for the proclamation's words.

```bash
uv run pytest -k ex2
```

Then give the herald some news:

```bash
uv run exercises/ex2_the_herald.py
```

Notice how `proclaim()` turns the graph's parts into simple dicts, like `{'kind': 'words', 'text': 'Hear'}`, so the code that shows them never needs to know about stream modes. The capstone uses the same idea to send the game's narration to a web page.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A model writes its reply a token at a time, and `stream_mode='messages'` hands each piece over as it's written.
2. A node needs no change: it calls `invoke()`, and LangGraph streams the model for you when you ask for `'messages'`.
3. Each part is `(chunk, metadata)`. `chunk.text` is the words, and `metadata['langgraph_node']` says which node wrote them.
4. Filter by node, and skip empty pieces, to show only the words the player should see.
5. `print(..., end='', flush=True)` shows each piece at once, on one line.

**Tomorrow:** async. One program, many players, nobody waiting in line.
