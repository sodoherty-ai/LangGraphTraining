# Day 4: Streaming from subgraphs, and a project made of parts

**Today:** watch the steps inside subgraphs as they happen, tell which subgraph each step came from, and lay out a project so each subgraph is a part you can read and test on its own.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week11_subgraphs/day4_streaming_and_structure
```

You'll need days 1 to 3, and week 9's streaming: `stream_mode` (`'updates'` and `'messages'`), and `version='v2'` parts with a `'type'` and `'data'`. Your `.env` needs a chat model for the demo. The tests use fake models.

## Where did that step come from?

In week 9's capstone, you met `subgraphs=True` in passing: without it, a stream only has parts from the parent. A subgraph is one node to the parent, so you'd see one update when it finishes, and nothing from inside it while it works.

With `subgraphs=True`, the stream has the parts from inside every subgraph too, and each part has a **namespace**, `part['ns']`, that says where it came from:

| `part['ns']` | The part came from |
|---|---|
| `()` | the parent graph itself |
| `('bard:1f0c3a...',)` | inside the subgraph in the parent's node `bard` |
| `('play_turn:9d2e...', 'play_turn:4b71...')` | a subgraph inside a subgraph: one entry per level |

Each entry is the node's name, a colon, and an id for that run of it. The name is the part you'll use.

---

## Learn: the festival

**Open `demos/the_festival.py` in your editor.** The harvest festival has two acts, and each is a subgraph: the juggler, and the bard, who writes a verse with your model. Run it:

```bash
uv run demos/the_festival.py
```

```
festival: open_gates
juggler: toss
juggler: catch
festival: juggler
bard: tune_lute
bard sings:
The first frost whispers through the trees,
A silver hush upon the breeze.
The fields are dressed in silent white,
And stars are born in morning light.
bard: sing
festival: bard
```

That was `qwen3:8b`. Your verse will be different. The numbered comments match these points:

1. **`subgraphs=True`** passes on the parts from inside each subgraph. It works with every stream mode, and with more than one, as here.
2. **`who()`** reads the namespace. An empty one is the festival itself. Otherwise the first entry, up to the colon, names the subgraph.
3. **The bard's words** come as `'messages'` parts, one piece at a time, as in week 9, with the bard's namespace.
4. **The updates** come from both levels. `juggler: toss` and `juggler: catch` are steps inside the juggler. `festival: juggler` is the parent's own update, when the whole juggler node finishes.

Why does this matter? A turn of Lanternfell runs graphs inside graphs. To show the player that the rules expert is searching, or to type out only the game master's words and not the story summary, you need to know where each part came from. That's tomorrow's capstone.

## A project made of parts

Lanternfell has grown one file a week. Most of those files hold a graph:

| File | Its graph | Week |
|---|---|---|
| `explore.py` | one turn of plain commands on the map | 3 |
| `game_master.py` | the game master's agent loop, which plays `explore.py` with tools | 5 |
| `choices.py` | the game master, with questions for the player | 7 |
| `memory.py` | one saved turn: the game master, with memories and the story so far | 8 |
| `rules.py` | the rules expert | 10 |

They already work like subgraphs: `memory.py`'s turn graph calls the game master's graph from a node, which plays `explore.py`'s graph inside a tool. What's missing is the top: one small graph that decides which part handles what the player typed. That's tomorrow's `world.py`.

A few habits keep a project of subgraphs easy to work in:

1. **One file per subgraph**, with its own state class, its nodes, and a `build_graph()` (or `build_...()`) that returns it compiled. Nothing in it knows who uses it.
2. **The parent imports the build functions**, and knows each subgraph's input and output, never its insides.
3. **Translate at the edge**, as on day 2. Each subgraph keeps its own words. Only the parent's node knows both.
4. **Test each subgraph on its own**, by invoking it directly. The parent's tests then only check its own job: which subgraph runs, and what's translated in and out. Each week's capstone tests were already tests of one subgraph.
5. **Imports go one way**: the parent imports its subgraphs, never the other way round. Otherwise Python can't load either.

## Do: exercise 1, the night watch

**Open `exercises/ex1_the_night_watch.py`.** Two patrols go out each night, and each is a subgraph. Write `who()`, which names the graph a part came from, and `night_log()`, which streams the night and writes a line for every step.

```bash
uv run pytest -k ex1
```

```bash
uv run exercises/ex1_the_night_watch.py
```

## Do: exercise 2, the storyteller

**Open `exercises/ex2_the_storyteller.py`.** The storyteller, a subgraph, tells a tale by the fire, and then the inn's graph asks the model for a title. Write `story_words()`, which streams the evening and passes on only the storyteller's words.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_storyteller.py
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

1. Without `subgraphs=True`, a stream only has the parent's parts. With it, the parts from inside every subgraph come too.
2. Each part's namespace, `part['ns']`, says where it came from: `()` for the parent, one entry per level of subgraph.
3. An entry is the node's name, a colon, and an id. The name tells you which subgraph it was.
4. Lay out a big project with one file per subgraph, each with its own build function and tests, and a small parent that imports them.
5. Translate at the edge, and import one way: parent to subgraph.

**Tomorrow:** the capstone. Lanternfell gets a small main graph, with the game's turn and the rules expert as its subgraphs.
