# Week 10: Retrieval (RAG)

Hollowmere has players now, and players have questions. A chat model will answer every one of them, and make up the answers it doesn't know. This week you'll teach a graph to look things up first: search a pile of documents by meaning, answer only from what it found, cite where each fact came from, check its own work, and say "I don't know" when the documents don't say.

By the end of the week, Hollowmere has a rules expert: a player support assistant that answers from the game's rulebook, with citations, and refuses to make up rules.

## This week

| Day | Lesson | You'll do | Time |
|---|---|---|---|
| 1 | [Documents and vector stores](day1_documents_and_vector_stores/README.md) | Name the beasts in the bestiary, then cut the guild charter into rules | 45 min |
| 2 | [Retrieve, then answer](day2_retrieve_then_answer/README.md) | Answer from the chronicles, then list the notices an answer cites | 45 min |
| 3 | [Grade, rewrite and retry](day3_grade_and_retry/README.md) | Find a lost scarf, then search the map room in other words | 50 min |
| 4 | [Checking answers and citations](day4_checking_answers/README.md) | Check the notary's citations, then the magistrate's facts | 50 min |
| 5 | [Capstone: the rules expert](day5_capstone/README.md) | Answer players' questions from the rulebook, and never make up a rule | 1 hour |

## By the end of the week you'll be able to

- keep documents with metadata in a vector store, and search them with a retriever
- cut a long text into chunks that each know where they came from
- build a retrieve-then-answer graph whose answers cite numbered, fenced sources
- grade retrieved documents with structured output, and rewrite the search when none help
- check an answer's citations with code and its facts with a model, and retry once
- end with "I don't know" instead of a made-up answer

## Before you start

You should have finished [week 9](../week09_streaming_and_async/README.md). This week uses week 8's embedding models, so check the `EMBEDDINGS_PROVIDER` line in your `.env` (week 8, day 2 explains it). The built-in `words` one works for everything, and a real one like Ollama's `nomic-embed-text` gives better searches.

### Which model this week

If you use Ollama, switch to `qwen3:8b` for this week, in your `.env`:

```
LLM_MODEL=qwen3:8b
```

Fetch it first with `ollama pull qwen3:8b` if you haven't. With thinking off, `granite4.2` turns out to be too cautious for answering from sources: when a source says "a loaf costs two copper coins at the bakery on Mill Lane", it answers "Where can I buy bread?" with "I don't know". In our tests, `qwen3:8b` and `llama3.1:8b` answered every such question, and still said "I don't know" when the sources really didn't cover it. `granite4.2` with `LLM_THINKING=true` did too, but slower. Day 2 shows how to spot this problem yourself. Claude and OpenAI models are fine as they are.

Day 1 doesn't use a chat model. The demos on days 2 to 4, and the capstone, use your model, and make several calls per question, so a small local model takes a little while. The tests use fake models and the `words` embedder, as always.

There's nothing new to install. From the top of the repo, check everything works:

```bash
uv run pytest week10_retrieval_rag --solutions
```

The last line of the output should say `54 passed`. Then start with [day 1](day1_documents_and_vector_stores/README.md).
