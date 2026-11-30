# Day 2: An LLM inside a node

**Today:** how a node calls a model, how to pass the model in, prompt templates, chat graphs, and the provider differences that matter.
**Time:** about 50 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week04_adding_an_llm/day2_llm_in_a_node
```

Yesterday you called a model from plain Python. Today the call moves inside a graph node, which is where it lives for the rest of the course.

---

## Learn: a model inside a node

A node that calls a model needs two things: the state, which you've used since week 1, and the **model**. You could call `get_model()` inside the node, but then the tests couldn't swap in a fake model. So instead, the graph is given the model when it runs, in its **context**.

**Open `demos/tavern_rumour.py` in your editor.** Run it:

```bash
uv run demos/tavern_rumour.py
```

```
{'town': 'Lanternfell', 'mood': 'nervous', 'rumour': 'They say the old well whispers names at midnight, and three of them belong to people still living.'}
{'town': 'Lanternfell', 'mood': 'cheerful', 'rumour': "Word is the miller's goat won the harvest fair again, and nobody knows how it entered."}
```

The numbered comments match these points:

1. **A prompt template.** `RUMOUR_PROMPT` is an ordinary string with `{town}` and `{mood}` gaps. The node fills them from the state with `.format()`. That's all a prompt template is.
2. **The context.** `Context` is a small dataclass holding the model. The context is for things a node **uses** but that aren't part of the state: the model, a database connection, the player's id. It's the same for the whole run, and nodes don't change it.
3. **The `runtime` argument.** A node that wants the context takes a second argument, `runtime: Runtime[Context]`. LangGraph sees it and passes it in. `runtime.context.model` is the model.
4. **`context_schema`.** Passing `context_schema=Context` to `StateGraph()` says what kind of context this graph needs. It works without it, but with it your editor can check you're using the context properly, and later LangGraph tools can show it.
5. **Passing the context.** `invoke(state, context=Context(model=...))`. In `__main__` that's the real model. In the tests, it's a fake.

Notice the node only returns `rumour`. The rest of the state is untouched, just like every node you've written before. A node that calls a model is still just a node.

**Is this how real projects do it?** Yes. Passing the model in the context is a normal production pattern, and it's what makes LLM code testable. Two things to know for later:

- **The context isn't saved.** In week 6 you'll meet checkpointers, which save the state between runs. They don't save the context. So you pass the context on **every** `invoke()`, including when you resume a paused run in week 7.
- **Over a web API, the context arrives as JSON.** When the graph runs behind a server (week 16), callers can't send a Python model object. They send settings instead, like a model name, and the node builds the model from them (and keeps it, rather than building a new one on every call).

There's another common way to do the same job: `build_graph(model)` takes the model as an argument, and the nodes are defined inside it so they can use it. That's fine too, when a graph always uses one model. This course uses the context, because it keeps every node a plain top-level function, and it's the same mechanism you'll use for things like the player's id.

## Do: exercise 1, name the quest

**Open `exercises/ex1_name_the_quest.py`.** Write `name_quest()`, and add the context schema in `build_graph()`. Both have their instructions in their docstrings.

```bash
uv run pytest -k ex1
```

Then run it to get a real title:

```bash
uv run exercises/ex1_name_the_quest.py
```

Models love adding things you didn't ask for, like quote marks round a title, even when the prompt says "title only". Cleaning up the reply in your node, like the `.strip()` here, is normal. Tomorrow you'll learn a much stronger way to get exactly the shape you want.

## Learn: a chat graph

In week 2 you met `add_messages`, the reducer for chat history, with the echo bot. Now a real model can do the replying.

**Open `demos/chat_graph.py` in your editor.** Run it:

```bash
uv run demos/chat_graph.py
```

```
You:   What is Lanternfell famous for?
Guide: Lanternfell is known for its misty lake and the old Watchtower on the northern hill.
You:   Is it safe at night?
Guide: Mostly, though locals avoid the Hedge Maze after dark.
The state now holds 4 messages.
```

1. **`MessagesState`** is a ready-made state from LangGraph, with one key, `messages`, that uses `add_messages`. Returning `{'messages': [reply]}` **adds** the reply to the history. You could write it yourself as a `TypedDict`, but it's so common that LangGraph includes it.
2. **The system prompt is added in the node**, just for the call. It isn't saved in the state. That keeps the history clean, and means the user can never change it.
3. **The history is passed back in each time.** The graph forgets everything between runs, so the caller keeps `messages` and sends them back with the next question. In week 6 a checkpointer will remember for you.

## Do: exercise 2, the oracle

**Open `exercises/ex2_the_oracle.py`.** Write the `oracle` node and `build_graph()`. It's the chat graph from the demo, with a mysterious oracle instead of a guide.

```bash
uv run pytest -k ex2
```

Then ask the oracle something:

```bash
uv run exercises/ex2_the_oracle.py
```

## Learn: provider differences that matter

`get_model()` hides most of the differences between Claude, OpenAI and Ollama. These are the ones that can still catch you out:

| Difference | What to do |
|---|---|
| A reply's `.content` is sometimes a string, and sometimes a list of blocks (Claude does this when it uses tools, which you'll see in week 5). | Use `.text`. It always gives you a plain string. |
| Claude takes one system prompt, at the start. | Put one `SystemMessage` first, as in today's demos. Don't add more later in the history. |
| Claude needs a maximum reply length on every call. | `get_model()` sets `MAX_TOKENS` for every provider, which also stops a runaway reply from costing much. |
| Small local models (Ollama) follow instructions less reliably, and run more slowly on most laptops. | Keep prompts short and clear. If a result looks odd, try the same prompt on another provider. |
| Every provider has rate limits and the occasional outage. | Day 4 covers handling errors. |
| Each model has its own style. The same prompt gives different answers. | Never test for an exact reply from a real model. Test with a fake, as the exercises do. |

If you have keys for more than one provider, try changing `LLM_PROVIDER` in `.env` and running today's demos again. No code changes.

---

## Quiz: check what stuck

Six quick questions on today. Open `quiz.html` in your web browser. It's in this day's folder, so you can double-click it in your file manager, or open it from the terminal:

```bash
open quiz.html        # macOS
start quiz.html       # Windows
xdg-open quiz.html    # Linux
```

## Today you learned

1. A node calls a model just like plain Python does, and returns what it needs from the reply.
2. Pass the model in through the **context**: a `Context` dataclass, `context_schema=Context`, a `runtime` argument, and `invoke(..., context=...)`.
3. A prompt template is a string with gaps, filled from the state with `.format()`.
4. `MessagesState` holds a chat history. Add the system prompt in the node, not the state.
5. Use `.text` for a reply's text, put one system prompt first, and never test for an exact reply from a real model.

**Tomorrow:** structured output, so the model's reply comes back as a Python object you can trust.
