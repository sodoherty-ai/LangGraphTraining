# Day 2: A subgraph with a state of its own

**Today:** use a subgraph whose state has nothing in common with its parent's, by calling it from a node that translates in and out.
**Time:** about 40 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week11_subgraphs/day2_different_state
```

You'll need yesterday's subgraphs, and week 4's context (`context_schema=` and `runtime.context`). Your `.env` needs a chat model for exercise 2's last step. The tests use fake models, as always.

## Two graphs, two languages

Yesterday's bakery shared `flour` and `loaves` with market day, so it could be added as a node. Often a subgraph speaks a different language. Week 10's rules expert knows a `question`, `documents` and an `answer`. The game knows an `explorer`, an `action` and a `reply`. Not one key in common.

You could rename the rules expert's keys to match the game's, but then it's no longer a part you can use anywhere else. Instead, the parent gets a node that translates:

1. take what the subgraph needs from the parent's state, under the subgraph's names
2. `invoke()` the subgraph
3. put what the parent needs from the result back, under the parent's names

| The subgraph's state | How to use it |
|---|---|
| shares keys with the parent | add it as a node: `add_node('bake', build_bakery())` (day 1) |
| has keys of its own, with nothing in common | call it from a node, and translate in and out (today) |

---

## Learn: the herbalist

**Open `demos/the_herbalist.py` in your editor.** Guests at the Lantern Inn complain of aches and colds, and the innkeeper sends for the herbalist. She knows herbs and brews, not guests and complaints. Run it:

```bash
uv run demos/the_herbalist.py
```

```
Ada comes down to the bar:
  send_for_remedy: Ada has a headache
    herbalist: gather willow bark
    herbalist: steep it for 10 minutes
  serve: Ada gets a cup of willow bark tea, steeped 10 minutes
Bram comes down to the bar:
  send_for_remedy: Bram has a cold
    herbalist: gather elderflower
    herbalist: steep it for 5 minutes
  serve: Bram gets a cup of elderflower tea, steeped 5 minutes
Wren comes down to the bar:
  send_for_remedy: Wren has a broken heart
  serve: Wren gets a warm bed and a kind word
```

The numbered comments match these points:

1. **The herbalist's state** has `herb`, `minutes` and `brew`. The inn's has `guest`, `complaint` and `remedy`. Nothing is shared.
2. **Translate in.** `send_for_remedy` turns the complaint into the herb the herbalist needs. That's the herbalist's whole input: `{'herb': herb}`.
3. **`invoke()`** runs the herbalist, as you'd run any graph, and returns her final state.
4. **Translate out.** The node returns `{'remedy': result['brew']}`: the one thing the inn needs, under the inn's name. Her `minutes` stay with her.
5. **To the inn, `send_for_remedy` is an ordinary node.** The herbalist is hidden inside it, so a node can also decide not to call her at all, as for Wren.

`build_herbalist()` compiles the herbalist each time the node runs. Compiling a small graph is quick. A big one can be compiled once, and passed in with the context.

A subgraph called from a node is still a subgraph. LangGraph knows it ran inside the parent, so on day 3 its saves and questions work, and on day 4 you'll stream its steps.

## Different context, too

A subgraph can have a context of its own, as week 10's rules expert does: a model and a retriever. The parent's context might hold only the model. The translating node builds the subgraph's context from the parent's, and passes it with `invoke(..., context=...)`. That's exercise 2, and the capstone's rules expert works the same way.

## Do: exercise 1, the scribe

**Open `exercises/ex1_the_scribe.py`.** The post office takes letters by word of mouth, and the scribe writes them out on a scroll. Write the `write_letter` node, which translates the sender and message in, and the scroll out.

```bash
uv run pytest -k ex1
```

```bash
uv run exercises/ex1_the_scribe.py
```

## Do: exercise 2, the fortune teller

**Open `exercises/ex2_the_fortune_teller.py`.** At the harvest fair, the fortune teller reads a card for each visitor's wish. Her context has a model and her deck of cards. Write the `visit_teller` node, which builds her context from the fair's, and translates the wish in and the fortune out.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_fortune_teller.py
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

1. A subgraph whose state has nothing in common with its parent's is called from a node.
2. That node translates in (the parent's keys to the subgraph's), invokes the subgraph, and translates out (the result's keys to the parent's).
3. Only what the node returns reaches the parent. The subgraph's other keys stay with it.
4. The node can build the subgraph's context from the parent's, and pass it with `context=`.
5. Shared keys: add the subgraph as a node. Nothing in common: call it from a node.

**Tomorrow:** saves and questions. What happens when a subgraph calls `interrupt()`, and what a checkpointer keeps for it.
