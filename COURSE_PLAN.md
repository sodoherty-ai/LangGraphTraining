# LangGraph: Newbie to Expert

A 16 week course, one concept per week, followed by expert capstones. Every week adds a piece to one running project, **Helpdesk**, a customer support agent for a made-up online shop called Northwind Goods. By the end, Helpdesk is a deployed, multi-agent system with memory, human approvals, evals and crash recovery.

Assumes you already know Python well. No Python basics are covered.

## How the course works

**Time per week:** about 4 to 6 hours. Roughly 1.5 hours of lesson and demos, 1.5 hours of exercises, 2 hours on the capstone step.

**Folder layout for each week**

```
weekNN_topic/
  README.md       the lesson: concept, why it exists, diagrams, walkthrough
  demos/          runnable code used in the lesson
  exercises/      3 to 5 short drills, stubbed with TODOs
  tests/          pytest checks for the exercises
  solutions/      reference answers
  capstone.md     this week's Helpdesk step and acceptance criteria
```

**The capstone package**

```
helpdesk/         your capstone, grows every week
```

The capstone's acceptance tests live in each week's `tests/` folder, next to the exercise tests. Each week's reference version of Helpdesk is in that week's `solutions/capstone/` folder.

**Checking your work**

```bash
uv run pytest weekNN_topic              # your exercises and capstone
uv run pytest weekNN_topic --solutions  # the same tests against the reference answers
```

Each finished week is tagged in git (`week-01`, `week-02`, ...). You can diff one week against the next, or reset to the reference version if your own build goes sideways.

**Tests and cost.** Exercises and capstone tests use fake chat models wherever possible, so `pytest` is free, fast and deterministic. You only spend money (or local GPU time) when you run things against a real model.

**Provider agnostic.** All code goes through one `get_model()` helper, configured by environment variables. Claude, OpenAI and Ollama are all supported. Switching provider means changing `.env`, not code. Week 4 covers the setup for all three.

---

## Part 1: Foundations

### Week 1: Graphs without an LLM

LangGraph is a state machine library first and an LLM library second. This week has no models at all, so the mechanics are clear before anything gets fuzzy.

**Topics**
- What LangGraph is, and where it sits next to LangChain
- `StateGraph`, nodes as plain functions, edges, `START` and `END`
- Compiling and invoking a graph
- How a node's return value updates state
- Drawing the graph (Mermaid and PNG)
- Project setup with uv

**Exercises**
- A three-step text pipeline (clean, count, summarise stats)
- Fix a broken graph that never reaches `END`
- Draw a graph and predict its output before running it

**Capstone step:** Helpdesk v0.1. A ticket triage pipeline that takes a ticket, extracts the order number with a regex, tags it with keyword rules (billing, technical, general) and sets a priority.

**Done when:** `helpdesk.triage(ticket)` returns a tagged ticket and all week 1 tests pass.

### Week 2: State in depth

Most LangGraph bugs are state bugs. This week makes state predictable.

**Topics**
- `TypedDict`, Pydantic and dataclass state, and when to use each
- Reducers and `Annotated`: why a list gets overwritten instead of appended
- `add_messages` and `MessagesState`
- Input and output schemas (what callers see vs what nodes see)
- Private state passed between nodes
- Validation with Pydantic state

**Exercises**
- Write a custom reducer that merges dictionaries
- Spot the overwrite bug in a three-node graph
- Split a graph's public and internal state

**Capstone step:** Helpdesk v0.2. Tickets carry a message history, metadata, and an audit trail that every node appends to. The public input is just the customer's message.

**Done when:** the audit trail lists every node visited, in order.

### Week 3: Branching, loops and Command

**Topics**
- Conditional edges and routing functions
- Path maps, and why they matter for drawing and safety
- Cycles and loops
- Recursion limits and `GraphRecursionError`
- `Command`: update state and route in a single return
- When to use conditional edges vs `Command`

**Exercises**
- A number guessing game as a loop
- Refactor a conditional edge into `Command`
- Make a runaway loop fail cleanly with a recursion limit

**Capstone step:** Helpdesk v0.3. Routes to billing, technical or general handler nodes. If the ticket has no order number when one is needed, it loops through a "clarify" node (max 2 attempts) before escalating.

**Done when:** the routing tests cover every branch, including the escalation after two failed clarifications.

### Week 4: Adding an LLM (Claude, OpenAI and Ollama)

**Topics**
- Chat models and message types (system, human, AI, tool)
- `init_chat_model` and a single `get_model()` helper driven by `.env`
- **Connecting to each provider**
  - Claude: `langchain-anthropic`, API key, model choice
  - OpenAI: `langchain-openai`, API key, model choice
  - Ollama: install, pull a model, `langchain-ollama`, and which local models handle tool calling and structured output well
- Differences that matter between providers: tool calling, structured output, token limits, cost
- Structured output with Pydantic (`with_structured_output`)
- Prompt templates in nodes
- Testing with fake chat models (`GenericFakeChatModel`) so tests never call a real API
- Keeping keys out of git

**Exercises**
- Run the same graph against all the providers you have set up and compare the results
- Structured extraction of fields from a messy email
- Write a test for an LLM node using a fake model

**Capstone step:** Helpdesk v0.4. The keyword classifier is replaced by an LLM that returns a structured `Classification` (category, priority, sentiment, order number). The week 3 router stays the same.

**Done when:** the classifier tests pass with the fake model, and a demo run works against at least one real provider.

### Week 5: Tools and the agent loop

**Topics**
- Defining tools with `@tool`, and good tool descriptions
- `bind_tools` and reading tool calls off an AI message
- `ToolNode` and `tools_condition`
- Building the ReAct loop by hand
- Then the prebuilt agent (`create_agent`), and what it hides from you
- Tool errors and returning them to the model
- Passing runtime context to tools (such as the customer id) without the model seeing it

**Exercises**
- A calculator agent built by hand, no prebuilts
- Make an agent recover from a tool that raises
- Rebuild the same agent with the prebuilt and compare traces

**Capstone step:** Helpdesk v0.5. The billing and technical handlers become tool-using agents with `lookup_order`, `get_shipping_status`, `search_faq` and `check_refund_eligibility`, backed by a fake SQLite shop database.

**Done when:** "Where is my order 1042?" leads to the right tool calls and a grounded answer.

---

## Part 2: Making it real

### Week 6: Persistence and time travel

**Topics**
- Checkpointers: `InMemorySaver`, SQLite, Postgres
- Threads and `thread_id`
- `get_state` and `get_state_history`
- Replaying from a past checkpoint
- Forking: edit past state and branch from it
- `update_state` and acting "as" a node
- What gets saved, and how big it gets

**Exercises**
- Find the checkpoint where an agent made a bad decision
- Fork a conversation and take it down a different path
- Swap the in-memory saver for SQLite without touching graph code

**Capstone step:** Helpdesk v0.6. Multi-turn conversations per customer thread, stored in SQLite, that survive a restart. Adds a small CLI to resume any thread.

**Done when:** you can kill the process mid-conversation, restart it and carry on.

### Week 7: Human in the loop

**Topics**
- `interrupt()` and why it needs a checkpointer
- Resuming with `Command(resume=...)`
- Patterns: approve or reject, edit before running, review tool calls, collect missing input
- Multiple interrupts in one node, and the rules for re-running nodes
- Static breakpoints for debugging (`interrupt_before` and `interrupt_after`)

**Exercises**
- An approval gate before a "send email" tool
- Let a human edit a draft before it is sent
- Validate human input and ask again when it is wrong

**Capstone step:** Helpdesk v0.7. Refunds above a set amount pause for a supervisor, who can approve, reject, or change the amount. Every reply flagged as an angry customer goes to human review before sending.

**Done when:** a pending refund can be approved hours later from a separate process.

### Week 8: Long-term memory

**Topics**
- Short-term memory (thread state) vs long-term memory (the Store)
- `InMemoryStore` and `PostgresStore`, namespaces and keys
- Semantic search over memories with embeddings (provider agnostic again)
- Deciding what to remember: in the hot path vs in the background
- Memory types: facts, past episodes, instructions
- Trimming and summarising long conversations

**Exercises**
- A notes agent that remembers your preferences across threads
- Summarise a conversation once it passes a token budget
- Scope memories per user so nothing leaks between customers

**Capstone step:** Helpdesk v0.8. Remembers each customer's preferences and history across conversations ("prefers email", "had a damaged delivery last month") and uses them in replies. Long threads get summarised automatically.

**Done when:** a new thread for a returning customer picks up what Helpdesk learned before, and two customers never see each other's memories.

### Week 9: Streaming and async

**Topics**
- Stream modes: `values`, `updates`, `messages`, `custom`, `debug`, and combining them
- Streaming LLM tokens from inside nodes
- Custom progress events from nodes and tools
- Async nodes and `astream`
- Serving a graph behind FastAPI with server-sent events
- Handling interrupts while streaming

**Exercises**
- Print a live progress view of a multi-step graph
- Stream tokens only from one specific node
- Convert a sync graph to async and measure the difference

**Capstone step:** Helpdesk v0.9. A FastAPI service with a streaming chat endpoint, showing tool activity ("Checking your order...") as it happens.

**Done when:** tokens and progress events arrive live in a client, and interrupted refunds still work over the API.

### Week 10: Retrieval as a graph (agentic RAG)

**Topics**
- Basic retrieval: embeddings, a vector store, a retriever node
- Why one-shot RAG fails, and how a graph fixes it
- Grading retrieved documents for relevance
- Rewriting the query and retrying
- Checking the answer for hallucinations against the sources
- Citations

**Exercises**
- A plain retrieve-then-answer graph
- Add a relevance grader and a query rewrite loop
- Make the graph say "I don't know" when the knowledge base has no answer

**Capstone step:** Helpdesk v0.10. Answers policy questions (returns, warranty, shipping) from a markdown knowledge base, with citations, and refuses to make up policy.

**Done when:** a set of policy questions is answered with correct citations, and out-of-scope questions get a clean refusal.

---

## Part 3: Advanced

### Week 11: Subgraphs and composition

**Topics**
- Adding a compiled graph as a node
- Shared state keys vs fully separate state with a translation step
- Checkpointing inside subgraphs, and namespaces
- Interrupts inside subgraphs
- Streaming and inspecting subgraph state
- Structuring a large graph project

**Exercises**
- Reuse one subgraph inside two different parent graphs
- Wrap a subgraph whose state shape is different from its parent's
- Resume an interrupt that happened deep inside a subgraph

**Capstone step:** Helpdesk v0.11. The week 10 RAG flow becomes a standalone `knowledge` subgraph, and the refund flow becomes a `refunds` subgraph. The main graph gets smaller and easier to read.

**Done when:** each subgraph has its own tests and the end-to-end tests still pass.

### Week 12: Multi-agent systems

**Topics**
- When multiple agents help, and when they only add cost
- Supervisor architecture
- Handoffs between agents with `Command(goto=..., graph=Command.PARENT)`
- Swarm style, where agents hand off to each other directly
- Hierarchical teams
- Sharing state between agents vs keeping it private
- The `langgraph-supervisor` and `langgraph-swarm` libraries, and building the same thing by hand

**Exercises**
- A two-agent writer and critic loop
- Build a supervisor by hand, then rebuild it with the library
- Handoff with context: pass only what the next agent needs

**Capstone step:** Helpdesk v0.12. A front-desk supervisor hands off to Billing, Technical and Escalation agents. Agents can hand off to each other ("this billing issue is really a broken device").

**Done when:** a mixed ticket gets handled by two agents in the right order, with one coherent reply to the customer.

### Week 13: Parallelism and map-reduce

**Topics**
- Parallel branches and fan-out/fan-in
- The `Send` API for dynamic fan-out
- Reducers that are safe when branches run at the same time
- Deferred nodes that wait for all branches
- Concurrency limits (`max_concurrency`)
- Map-reduce over large inputs

**Exercises**
- Summarise ten documents in parallel and combine the results
- Find and fix a race where parallel branches overwrite each other
- Generate several candidate answers in parallel and pick the best

**Capstone step:** Helpdesk v0.13. A batch mode that triages an overnight backlog of tickets in parallel and produces a morning report: counts by category, urgent items, and suggested replies.

**Done when:** 100 tickets get processed under a concurrency limit, and the report matches the expected totals.

### Week 14: Reliability and the Functional API

**Topics**
- Retry policies per node
- Node caching (`CachePolicy`)
- Timeouts, fallbacks and graceful degradation
- Durable execution: what happens when a process dies mid-run
- Idempotent side effects (do not refund twice)
- The Functional API: `@entrypoint` and `@task`, and when it beats a graph

**Exercises**
- Make a node survive a tool that fails 50% of the time
- Crash a run halfway through and resume it without repeating side effects
- Rewrite a small graph with the Functional API

**Capstone step:** Helpdesk v0.14. The shop API is made flaky on purpose. Helpdesk retries, falls back to a cheaper model when the main one is down, caches FAQ lookups, and never issues a refund twice, even after a crash.

**Done when:** the chaos tests pass (random tool failures plus a forced crash during a refund).

### Week 15: Observability and evaluation

**Topics**
- Tracing with LangSmith: setup, reading traces, metadata and tags
- Building a dataset from real traces
- Evaluators: exact match, custom code, LLM-as-judge
- Trajectory evals (did the agent take the right path, not only give the right answer)
- Comparing prompts and models side by side
- Running evals in CI as a quality gate
- A short note on OpenTelemetry for teams that cannot use LangSmith

**Exercises**
- Trace a failing run and find the bad step
- Write an LLM-as-judge evaluator for reply tone
- Compare two providers on the same dataset

**Capstone step:** Helpdesk v0.15. An eval suite of about 30 tickets covering routing accuracy, tool-call correctness, policy accuracy and tone. A script fails if scores drop below a threshold.

**Done when:** the eval run produces a scorecard, and a deliberately broken prompt gets caught.

### Week 16: Deployment

**Topics**
- `langgraph.json` and project structure for deployment
- `langgraph dev` and LangGraph Studio for visual debugging
- The LangGraph server: assistants, threads, runs, background runs, cron jobs
- The Python SDK client
- Self-hosting options with Docker and Postgres
- Configuration per environment, and secrets
- Auth and multi-tenancy basics

**Exercises**
- Run any earlier week's graph in Studio and step through it
- Call a deployed graph from the SDK, including resuming an interrupt
- Schedule a cron run

**Capstone step:** Helpdesk v1.0. Packaged and running on the LangGraph server with Postgres, the batch report on a nightly cron, and a small client that handles chat and refund approvals.

**Done when:** a fresh clone can be brought up with one command, and the full test and eval suites pass against it.

---

## Expert capstones

No lessons. Each comes with a brief, a starter repo with fixtures, and acceptance tests. Pick two, or do all three. Expect 2 to 3 weeks each.

### A. Deep research agent

Takes a research question and produces a cited report.

- A planner breaks the question into sub-questions, and a human approves or edits the plan
- Parallel researcher subgraphs using `Send`, each with search and read tools
- A reflection loop that spots gaps and contradictions and sends researchers back out
- A token and cost budget the agent must stay inside, with graceful wrap-up when it runs low
- Every claim in the report links to a source
- Evals for factual accuracy, citation quality and coverage

### B. Incident response agent

Investigates a production incident from logs and metrics.

- Reads a simulated log and metrics feed, and forms ranked hypotheses
- Runs diagnostic commands in a sandbox (read-only by default)
- Any fix needs human approval, with the risk explained
- Long-running and durable: survives restarts in the middle of an investigation
- Writes a timeline and postmortem draft at the end
- Scored against scripted incidents with known root causes

### C. Document processing pipeline

Processes insurance claims at volume.

- Map-reduce extraction over a batch of mixed documents (forms, emails, PDFs as text)
- Validation rules with self-correction loops when extraction fails a check
- Confidence scoring, with low-confidence claims sent to a human review queue
- Fraud signals flagged by a separate agent
- Throughput and accuracy targets in the acceptance tests
- Full audit trail for every decision

---

## Summary table

| Week | Concept | Helpdesk after this week |
|---|---|---|
| 1 | Graphs without an LLM | Rule-based ticket triage |
| 2 | State in depth | Message history and audit trail |
| 3 | Branching, loops, Command | Routing with a clarify loop |
| 4 | Adding an LLM (Claude, OpenAI, Ollama) | LLM classifier with structured output |
| 5 | Tools and the agent loop | Looks up orders and shipping |
| 6 | Persistence and time travel | Conversations survive restarts |
| 7 | Human in the loop | Refunds need supervisor approval |
| 8 | Long-term memory | Remembers customers across threads |
| 9 | Streaming and async | Streaming FastAPI service |
| 10 | Agentic RAG | Answers policy questions with citations |
| 11 | Subgraphs | Knowledge and refunds as subgraphs |
| 12 | Multi-agent | Supervisor with specialist agents |
| 13 | Parallelism and map-reduce | Overnight batch triage report |
| 14 | Reliability, Functional API | Survives failures and crashes |
| 15 | Observability and evals | Eval suite as a quality gate |
| 16 | Deployment | v1.0 deployed |
| + | Expert capstones | Research, incident response, claims processing |
