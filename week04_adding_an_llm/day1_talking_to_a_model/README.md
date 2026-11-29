# Day 1: Talking to a model

**Today:** what an LLM call is, how to set up Claude, OpenAI or Ollama, and how to send messages.
**Time:** about 50 minutes, plus setup.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week04_adding_an_llm/day1_talking_to_a_model
```

This week adds new packages, so install them first:

```bash
uv sync
```

For three weeks, every decision in your graphs was plain Python: an `if` in a router, a number in the state. This week a **large language model** (LLM) joins in. It's the same kind of AI you've chatted with in a browser, but called from your own code.

---

## Learn: what an LLM call is

An LLM call is simple: you send some text, and the model sends back some text. That's it. There's no magic connection, no memory, nothing running in the background. Each call is one request and one reply, like loading a web page.

The model runs on someone else's computer (Anthropic for Claude, OpenAI for GPT), or on your own (Ollama). You pay for the big providers by the **token**, a chunk of a word, roughly four letters. A whole week of this course costs a few cents with the small models it uses.

## Do: choose a provider and set it up

You only need **one** of these. Pick whichever suits you:

| Provider | Cost | What you need |
|---|---|---|
| Claude (Anthropic) | Pay per use, a few cents for this course | An API key from [console.anthropic.com](https://console.anthropic.com) |
| GPT (OpenAI) | Pay per use, a few cents for this course | An API key from [platform.openai.com](https://platform.openai.com) |
| Ollama | Free, runs on your computer | [Ollama](https://ollama.com) installed, about 2 GB of disk, and a reasonably recent computer |
| Any OpenAI-compatible server | Depends on the server | Its address. LM Studio, vLLM, llama.cpp, LiteLLM and many others work this way |

**An API key is a password for your account.** Anyone who has it can spend your money. So it never goes in your code, and it never goes into git.

Instead, it goes in a file called `.env` at the top of the repo. The repo's `.gitignore` already lists `.env`, so git ignores it. There's a template to copy. From the **top of the repo**:

```bash
cp .env.example .env
```

Open `.env` in your editor and fill it in.

**For Claude:**

```
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...your key...
```

**For OpenAI:**

```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...your key...
```

**For Ollama:** install it, then download a small model once (it takes a few minutes):

```bash
ollama pull llama3.2
```

`llama3.2` is the default. To use a different model, download it the same way, and put its name in `LLM_MODEL` in `.env`. These are the models we tested on this course's demos:

| Model | Download | Speed | Weeks 1 to 4 | Week 5 agents | Notes |
|---|---|---|---|---|---|
| `llama3.2` (default) | 2 GB | Fastest | Good | Unreliable | Often stops an agent loop halfway |
| `granite4.2` | 5 GB | Medium | Good | Good | **Recommended from week 5.** Got every agent run right |
| `qwen3:8b` | 5 GB | Slow | Good | Mostly good | It "thinks" before answering, and about 1 reply in 4 came back empty |
| `qwen3:4b` | 2.5 GB | Slow | Good | Unreliable | Same thinking delay as `qwen3:8b`, with more empty replies |
| `llama3.1:8b` | 5 GB | Fast | Good | Unreliable | Sometimes calls tools in the wrong order |

Models that can "think", like `granite4.2` and the `qwen3` models, have thinking turned off by `get_model()`. Left on with nobody reading it, the thinking can use up the whole reply limit, and the reply comes back empty. To let one think, set `LLM_THINKING=true` in `.env`: replies get slower, and sometimes better. Leave it off for `llama3.2`, which can't think at all.

So start with `llama3.2`, and switch to `granite4.2` when you reach week 5. The 5 GB models need a computer with 16 GB of memory or more. On a laptop without a graphics card, every model is slower than on the Mac we tested on, the bigger ones most of all. Small models sometimes lose track of a conversation even when they're sent all of it, so if a reply looks odd, try a different model before suspecting your code.

```
LLM_PROVIDER=ollama
```

**For an OpenAI-compatible server:** many servers, local or hosted, accept the same requests as OpenAI. Use the `openai` provider, and give the server's address (usually ending in `/v1`) and a model it has:

```
LLM_PROVIDER=openai
OPENAI_BASE_URL=http://localhost:1234/v1
LLM_MODEL=the-model-name-your-server-uses
```

If the server needs a key, put it in `OPENAI_API_KEY`. If not, leave that empty. Not every server supports every feature: if day 3's structured output fails on yours, try a different model on the server, or another provider for that day.

Then check git can't see your key. From the top of the repo, run `git status`. `.env` should **not** be in the list. If it is, stop and ask for help before you commit anything.

Each provider has a default model, set in `hollowmere/llm.py`. Models get replaced every few months, so if yours is retired, put a newer name in `LLM_MODEL` in `.env`.

## Learn: one helper for every provider

**Open `hollowmere/llm.py` in your editor**, at the top of the repo. It's done for you, and you'll use it for the rest of the course. Its job is to read `.env` and hand back a model. The numbered comments match these points:

1. `load_dotenv()` reads `.env` and copies its settings into the environment, where `os.getenv()` can find them.
2. It checks `LLM_PROVIDER`, and stops with a clear message if it's missing.
3. It checks the API key is there **now**, rather than failing on the first call with a confusing error.
4. It builds the model. Claude, OpenAI and Ollama each have their own class (`ChatAnthropic`, `ChatOpenAI`, `ChatOllama`), but they all share the same methods. So the rest of your code never needs to know which one it's talking to.
5. It switches on a ticking timer, `⠹ Waiting for llama3.2... 4s`, which shows while the model works and disappears when the reply arrives. A big local model can take a while, and this way you can tell it's busy rather than stuck. The timer lives in `hollowmere/waiting.py`, and you don't need to read it yet. Week 9 goes further, and streams the reply word by word.

That last point is why the course has one `get_model()`. To switch provider, you change one line in `.env`, and nothing else.

**Open `demos/first_call.py` in your editor.** Run it:

```bash
uv run demos/first_call.py
```

```
Using: ChatAnthropic
Reply: A text adventure is a game where you read descriptions and type commands to explore and solve puzzles.
Tokens: {'input_tokens': 18, 'output_tokens': 22, 'total_tokens': 40, ...}
```

Your reply will be different. LLMs don't give the same answer twice, and that's normal.

1. `get_model()` gives you the model from `.env`.
2. `invoke()` sends the text and waits for the reply. It's the same `invoke()` you've used on graphs.
3. The reply is a **message** object. `.text` is what the model wrote.
4. `usage_metadata` shows how many tokens went in and came out. That's what you're charged for.

If you get an error instead, read its last line. `Set LLM_PROVIDER in your .env file` or `Set ANTHROPIC_API_KEY in your .env file` means `.env` isn't filled in yet. An "authentication" error means the key is wrong. A "connection" error with Ollama means Ollama isn't running.

## Learn: messages

Sending one string is fine for a quick question. But usually you send a **list of messages**, each with a role:

| Class | Who it's from | What it's for |
|---|---|---|
| `SystemMessage` | You, the developer | The rules: who the model is, how to answer. Goes first. |
| `HumanMessage` | The user | What they said |
| `AIMessage` | The model | What it said earlier. `invoke()` returns one of these. |

You met `HumanMessage` and `AIMessage` in week 2, with the echo bot.

**Open `demos/messages.py` in your editor.** Run it:

```bash
uv run demos/messages.py
```

```
Section 1 (in character): Aye, one room left, and you'll pay up front.
Section 2 (no history sent, so it can't know): I'm sorry, but I don't have any record of a previous question.
Section 3 (history sent, so it knows): A room for the night, and I already told you it's five gold.
```

1. **Section 1.** The `SystemMessage` turns the model into Brom, a grumpy innkeeper, and it stays in character.
2. **Section 2.** A new call knows **nothing** about the last one. The model has no memory at all. This section is **meant** to fail: some models say they don't know, and some guess or make something up. Either way, it isn't remembering.
3. **Section 3.** To carry on a conversation, you send the whole history every time, including the model's own earlier replies as `AIMessage`s. That's how every chatbot works, under the hood. It also means a long chat costs more and more, because every call sends everything again.

## Do: exercise 1, ask the innkeeper

**Open `exercises/ex1_ask_the_innkeeper.py`.** Write `build_messages()` and `ask()`. Each has its instructions in its docstring.

Notice that `ask()` takes the model as an argument, instead of calling `get_model()` itself. That's on purpose. The tests pass in a **fake model**, which gives a reply they've chosen in advance. So the tests are free, need no key, and give the same result every time. You'll see how on day 4.

```bash
uv run pytest -k ex1
```

When the tests pass, run the file to ask a real innkeeper:

```bash
uv run exercises/ex1_ask_the_innkeeper.py
```

## Do: exercise 2, keep talking

**Open `exercises/ex2_keep_talking.py`.** Write `start_chat()` and `say()`, which keep the history for a conversation with Brom.

```bash
uv run pytest -k ex2
```

Then run the file and have a chat. Ask him something, then ask what you just asked. He remembers, because you send him the history.

```bash
uv run exercises/ex2_keep_talking.py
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

1. An LLM call sends messages and gets one message back. There's no memory between calls.
2. API keys go in `.env`, which git ignores. Never in your code.
3. `get_model()` reads `.env` and returns a model. Every provider's model has the same methods.
4. `SystemMessage` sets the rules, `HumanMessage` is the user, `AIMessage` is the model.
5. To hold a conversation, send the whole history every time.
6. Pass the model in as an argument, so tests can use a fake one.

**Tomorrow:** putting a model inside a graph node.
