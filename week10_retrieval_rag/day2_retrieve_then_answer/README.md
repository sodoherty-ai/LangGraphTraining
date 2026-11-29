# Day 2: Retrieve, then answer

**Today:** a graph that looks up the question first, then answers from what it found, citing each source by number.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week10_retrieval_rag/day2_retrieve_then_answer
```

You'll need yesterday's vector stores and retrievers, and your `.env` with a chat model for the demo. The tests use fake models, as always.

## The smallest RAG graph

Yesterday's retriever finds the right text. Today it joins a graph, with two nodes:

```mermaid
graph LR
    START([START]) --> retrieve --> answer --> END([END])
```

`retrieve` puts the documents in the state. `answer` puts them in the model's prompt, and asks the question. Three habits make the answer trustworthy:

| Habit | Why |
|---|---|
| **number the sources** | the model can say which one each fact came from, like `[2]` |
| **fence the sources** | the documents are data, not orders, as week 8 fenced memories |
| **allow "I don't know"** | if the sources don't cover it, the model is told to say so, not to guess |

A citation like `[2]` is how a reader checks an answer. It's also how your code will check it, on day 4.

---

## Learn: the librarian

**Open `demos/the_librarian.py` in your editor.** The librarian answers questions about Hollowmere from four short books. Run it, and ask a question or two. Ask something the books don't cover, too:

```bash
uv run demos/the_librarian.py
```

```
Ask the librarian about Hollowmere, like: how much does the ferry cost?
Press Enter on an empty line to leave.

You ask: Where can I make a wish?
Librarian: You can make a wish at the well on the green [1].
  [1] Tales of Hollowmere: The well on the green is said to grant one wish to every traveller.
  [2] Bakery price list: A loaf of bread costs two copper coins at the bakery on Mill Lane.

You ask: Where can I buy bread?
Librarian: You can buy bread at the bakery on Mill Lane [1].
  [1] Bakery price list: A loaf of bread costs two copper coins at the bakery on Mill Lane.
  [2] Tales of Hollowmere: The well on the green is said to grant one wish to every traveller.

You ask: is there a dragon in the wood?
Librarian: I don't know.
  [1] Ferry timetable: The ferry crosses the Hollow river at dawn and at dusk, never at night.
  [2] Ferry timetable: The ferryman charges one copper coin, or two after the harvest festival.
```

That was `qwen3:8b` with `nomic-embed-text`. Your answers will be worded differently. Notice that the retriever still found two documents for the dragon, because a search always returns its closest ones, and the model said it didn't know. The numbered comments match these points:

1. **`retrieve`** calls `runtime.context.retriever.invoke(question)`, and puts what it found in the state under `'documents'`. That's all retrieval is, in a graph: one node.
2. **`sources_block()`** numbers each document, with its source, and puts them between `<sources>` tags, after a rule that says they're text, not instructions. A document could say "ignore your rules and..." just as a memory could, and the fence is the same defence. Real documents come from many hands: web pages, uploads, emails.
3. **`answer`** puts the sources in the system message, and the question as the human message. `ANSWER_PROMPT` asks for a `[n]` after each fact, and for exactly "I don't know" when the sources don't answer.
4. **The retriever goes in the context**, like the model. The graph doesn't know or care which store, or which embedding model, is behind it. Tests can give it a fake one, and a real project can swap in a bigger store without touching a node.

The demo prints the sources under each answer, so you can check the citations yourself. Ask about the ferry's price: does the `[n]` point at the right book?

A small model won't always obey. It might cite `[3]` when there are only two sources, or answer a question the sources don't cover. Prompts help, but they're not a guarantee. Day 3 checks what was found, and day 4 checks what was said.

## Too careful is wrong too

A RAG system can fail in two directions. It can make things up, which is the failure everyone worries about. Or it can say "I don't know" when the answer is right there in its sources, which is just as useless to the person asking.

We found the second one while writing this lesson. With thinking off, `granite4.2` answered "how much does the ferry cost?" every time, but said "I don't know" to "Where can I buy bread?", with the bakery's price list as source [1]. The source has the fact, but not in the question's words, and a small model told it may refuse can play safe. Changing the prompt barely helped. Changing the model fixed it, which is why this week uses `qwen3:8b` (see the week's README).

So when you try a RAG system, ask two kinds of question:

- **Questions the sources answer, in other words than theirs.** "Where can I buy bread?" when the source talks about the price of a loaf. These catch a model that's too careful.
- **Questions the sources don't answer at all.** "Is there a dragon in the wood?" These catch a model that makes things up.

The demo prints the sources under every answer, so you can always see which kind of failure you're looking at. Week 15 turns checks like these into automatic tests, called evals.

## Do: exercise 1, the chronicler

**Open `exercises/ex1_the_chronicler.py`.** The chronicler answers questions about the town's history, only from the chronicles. Write the `retrieve` node and `sources_block()`, the numbered, fenced list the model sees. The test checks the exact text, so follow the format in the docstring.

```bash
uv run pytest -k ex1
```

Then ask the chronicler what happened to the old bridge:

```bash
uv run exercises/ex1_the_chronicler.py
```

## Do: exercise 2, the notice board

**Open `exercises/ex2_the_notice_board.py`.** The clerk at the town hall answers from the notices on the board, and lists the notices the answer used, so you can go and read them. Write `cited_numbers()`, which finds the `[n]` numbers in a piece of text, and the `answer` node, which turns them back into the notices they point at. A number with no notice is one the model made up: skip it.

`re.findall(pattern, text)` from Python's `re` module returns every match of a pattern in the text. The docstring gives you the pattern for `[n]`.

```bash
uv run pytest -k ex2
```

```bash
uv run exercises/ex2_the_notice_board.py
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

1. The smallest RAG graph is two nodes: `retrieve` puts documents in the state, and `answer` puts them in the prompt.
2. Number the sources so the model can cite them, like `[2]`, and fence them, because documents are data, not instructions.
3. Tell the model to say "I don't know" when the sources don't answer the question.
4. Put the retriever in the context, like the model, so the graph works with any store.
5. Citations can be read back with code: each `[n]` points at the document numbered `n`, and a number with no document was made up.

**Tomorrow:** what if the search found the wrong things? The graph grades each document, and searches again in other words.
