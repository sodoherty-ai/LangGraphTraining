# Course plan

The detailed outline of the course. If you're taking the course, you don't need to read this. [START_HERE.md](START_HERE.md) has everything you need. This is for anyone who wants to see the whole map, and it changes as the course is built.

## Shape of the course

- **16 weeks, one concept per week.** Each week is split into 5 days of 40 minutes to 2 hours, and each day has its own folder.
- **Every day interleaves learning and doing.** A short explanation of one idea, a demo to run, then an exercise on that idea straight away, checked by tests. Then the next idea.
- **The last day of each week is the capstone**, which adds the week's concept to Grafholt.
- **Provider agnostic.** From week 4, all model calls go through one `get_model()` helper configured by `.env`. Claude, OpenAI and Ollama are all covered. Tests use fake models, so they're free and give the same answer every time.

### The running capstone: Grafholt

Grafholt is an original fantasy text adventure. It starts fun and small, and turns professional as the course goes on:

- **Weeks 1 to 9: build the game.** Each week adds a feature a player would notice. The focus is on learning LangGraph through something enjoyable.
- **Weeks 10 to 16: run it like a product.** Grafholt "launches". The work shifts to what a real team would need: a support assistant, clean architecture, reliability, evals and deployment. Same codebase, more serious engineering.

Each week's reference version of Grafholt is in that week's capstone day folder, under `solutions/grafholt/`.

### How much help you get

| When you meet an idea | What the lesson gives you |
|---|---|
| The first time | A full explanation, a demo, and step-by-step exercise instructions |
| Using it again the same week | A shorter reminder and an exercise with hints |
| Using it in a later week | A goal and a pointer back to the week it was taught |
| Weeks 13 to 16 | Mostly a brief and acceptance tests, like a ticket at work |
| Expert challenges | A brief and tests only |

### Each week's folder

Each day gets its own folder, so a learner only ever looks at one day at a time and runs every command from inside it.

```
weekNN_topic/
  README.md               the week at a glance, with links to each day
  day1_topic/
    README.md             the lesson, mixing 'Learn' and 'Do'
    demos/                code the lesson asks you to run
    exercises/            exM_name.py, one file per exercise
    tests/                tests named test_exM_... so `uv run pytest -k exM` runs one exercise
    solutions/            reference answers
    quiz.html             about six multiple choice questions on the day's key points
  ...
  dayN_capstone/
    README.md             the capstone steps
    tests/                tests named test_stepM_... so `uv run pytest -k stepM` checks one step
    solutions/grafholt/ the reference Grafholt at the end of this week
    quiz.html             a quiz on the whole week
grafholt/               the learner's own capstone, at the repo root, installed by uv sync
```

`uv run pytest --solutions` runs any day's tests against its reference answers.

Every day ends with `quiz.html`: a single self-contained page that opens in a browser with no server or internet. Each question gives instant feedback with a short explanation for every answer, and shuffles its answers on each attempt.

Use descriptive names everywhere, including loop variables, tests and helpers: `node`, `from_node`, `to_node`, `error`, `dice`, never `fn`, `a`, `b`, `e`, `exc` or `rng`. A learner should never have to guess what a name holds.

Every router (a function passed to `add_conditional_edges`) has a name starting with `route_`, such as `route_by_weather` or `route_after_room`. Routers don't appear as boxes in the graph drawing, so the prefix is how a learner tells them apart from nodes. Nodes that return a `Command` are still nodes and keep plain names.

From week 4, a node that calls a model gets it from the graph's context (`runtime.context.model`), never from `get_model()` inside the node, so every test can pass in a fake model. Tests never call a real model.

In exercise files, the top docstring is a one or two line overview plus the test command. Each function's own instructions go in that function's docstring, right above where the learner writes the code.

When a week changes `grafholt/__main__.py`, the learner copies the new version from that week's `solutions/grafholt/` folder, so the game at the repo root always works with whatever weeks they have finished.

Every Python file uses the normal layout: imports and constants, then the state, nodes and a `build_graph()` that returns the compiled graph, then the run lines directly under `if __name__ == '__main__':` at the bottom (no `main()` in demos, exercises or solutions; the capstone's `__main__.py` keeps `main()` as its entry point). No code runs at module level between definitions.

---

## Part 1: The basics

### Week 1: Graphs without an LLM

No AI at all, so the mechanics are clear before anything gets unpredictable.

- **Day 1, your first graph.** What agents and LangGraph are. State, nodes, edges, compile, invoke.
- **Day 2, how state flows.** The five rules, especially "updates replace, they don't append".
- **Day 3, pipelines.** `add_sequence`, `invoke` vs `stream`, stream modes.
- **Day 4, when things go wrong.** The four common mistakes, drawing graphs, and how steps run (optional).
- **Day 5, capstone.** The **hero creator**: roll stats with a seed, class bonus, HP and gold, a title, and a character sheet. Playable with `uv run -m grafholt`.

### Week 2: State in depth

- **Day 1, reducers.** `Annotated` and `operator.add` on lists and numbers. Reducer keys start empty, the input goes through the reducer, the doubling trap, and `Overwrite`.
- **Day 2, your own reducers.** The `(current, update)` shape and three rules for writing one. A preview of `add_messages` and `MessagesState`.
- **Day 3, typed state.** The same state as a `TypedDict`, a dataclass and a Pydantic model. Defaults, validators, when the checks run, and when to use which.
- **Day 4, input, output and private state.** `input_schema` and `output_schema`, and private state passed between two nodes.
- **Day 5, capstone: inventory and adventure log.** One turn of the game as a graph: an inventory with a custom `merge_counts` reducer, gold and an adventure log with `operator.add`, a shop, searching and potions, and input and output schemas. The game keeps the adventurer between turns until week 6 adds persistence.

### Week 3: Branching and loops

- **Day 1, conditional edges.** Routers, `add_conditional_edges`, `Literal` return hints (for drawing and for catching typos), and path maps.
- **Day 2, loops.** A router that points back. The recursion limit as a step limit, set in the config, and catching `GraphRecursionError`.
- **Day 3, Command.** Updating the state and choosing the next node in one return, `Command[Literal[...]]` hints, loops with `Command`, and its two gotchas (extra edges still run, and a `goto` typo is only a warning).
- **Day 4, choosing and debugging.** When to use an edge, a router or a `Command`. Drawing, streaming the path taken, testing deciders directly, and the common symptoms.
- **Day 5, capstone: explore the map.** A new `explore.py` that reuses week 2's action nodes. A router picks the action, `walk` loops over the route with `Command`, a router decides what happens in each room, and a maze loops until the recursion limit catches the hero ("lost in the maze"). Locked door, key, trap, escape or death.

### Week 4: Adding an LLM (Claude, OpenAI and Ollama)

- **Day 1, talking to a model.** What an LLM call is. Choosing a provider, API keys in `.env` (git ignores it), and `get_model()` in `grafholt/llm.py`, which reads `.env` and returns `ChatAnthropic`, `ChatOpenAI` or `ChatOllama`. `SystemMessage`, `HumanMessage` and `AIMessage`, and sending the whole history because the model has no memory.
- **Day 2, an LLM inside a node.** Passing the model in the graph's context (`context_schema`, `Runtime[Context]`, `invoke(..., context=...)`) so tests can swap in a fake. Prompt templates. `MessagesState` chat graphs with the system prompt added in the node. Provider differences that matter.
- **Day 3, structured output.** `with_structured_output()` with Pydantic classes, descriptions as part of the prompt, `Literal` fields. A model's judgement stored in the state and acted on by a plain router.
- **Day 4, testing and failures.** `GenericFakeChatModel`, and the course's `fake_model` fixture (prompt recording, structured output, failing calls). Writing checks that catch broken code. `RetryPolicy` for failed calls, `include_raw=True` for bad replies, and keeping facts in code.
- **Day 5, capstone: the narrator.** A new `narrator.py`, four steps. An `Action` class and an `understand` node turn free text into a command for week 3's `explore.py`, a `play` node runs the turn, and a `narrate` node retells the log in a consistent style. The map logic stays in charge of what's possible.

### Week 5: Tools and agents

- **Day 1, tools.** `@tool` (the docstring and type hints are the model's description), `bind_tools`, reading `tool_calls`, running a tool with a tool call to get a `ToolMessage`, and one round by hand. Tool descriptions reach every provider, Ollama included, but the task still goes in a system prompt.
- **Day 2, the agent loop.** An agent node, `ToolNode`, a hand-written router, and the edge back. Then `tools_condition`, and a recursion limit with `GraphRecursionError` for a model that never stops.
- **Day 3, the prebuilt agent.** `create_agent()` from `langchain.agents` (it takes the model when built, so it goes in `build_agent(model)`). When to build the loop yourself. `ToolRuntime[Context]` gives tools the context (like the player) without the model seeing it.
- **Day 4, changing state, and when tools go wrong.** Tools read `runtime.state` and change it by returning a `Command` with a `ToolMessage`. Expected failures are messages, bad arguments go back to the model, bugs crash (or `handle_tool_errors=True`). Testing agents with fake tool calls, with checks run on mutants.
- **Day 5, capstone: the game master.** A new `game_master.py`, four steps. A `look` tool reads the explorer from the state. Five action tools (`go`, `search`, `buy`, `use`, `rest`) each call a given `play()` helper that runs week 3's `explore.py` and returns a `Command`, playing only the first action in a reply. A `game_master` agent node, and a hand-built loop with `tools_condition` and a retry policy. The model chooses, the tools decide.

---

## Part 2: Making it feel alive

### Week 6: Persistence and time travel

- **Day 1, checkpointers and threads.** `compile(checkpointer=InMemorySaver())`, `thread_id` in the config, input going on top of the saved state through the reducers, and `get_state()`. No model this week until the capstone.
- **Day 2, saving to disk.** `SqliteSaver` on a `sqlite3` connection, saves that survive a restart, `checkpointer.list(None)` and `delete_thread()`. What can be saved, and why the model stays in the context. `PostgresSaver` mentioned for later.
- **Day 3, history and replay.** `get_state_history()`, snapshot fields (`values`, `next`, `metadata['step']`, `config`), and replaying with `invoke(None, snapshot.config)`.
- **Day 4, changing the past.** `update_state()` on the newest save (through the reducers), forking from an old save, and `as_node`.
- **Capstone: save, load and undo.** A new `saves.py`: a one-node `play_turn` graph with a checkpointer, wrapping week 5's game master (or week 3's plain commands). Save slots are threads in a SQLite file, `new_game()` uses `update_state(as_node=...)`, and undo forks from the newest finished save of an earlier turn. "What if?" forks are an optional extra.

### Week 7: Human in the loop

- **Day 1, pausing for a human.** `interrupt()` and why it needs a checkpointer, `result['__interrupt__']`, resuming with `Command(resume=...)`, the node running again from the top, and reading a waiting thread with `get_state().interrupts`. No model on days 1 to 3.
- **Day 2, approve, edit or reject.** The prepare, review, act shape. Dicts as the interrupt value and the resume answer, a review node returning a `Command`, and sending a draft back with a note (a loop that pauses every round).
- **Day 3, asking until it's right.** `interrupt()` in a loop to validate answers, several interrupts matched by order, and the rules for code that runs again on resume: side effects in their own node, the same order every time, no `except Exception` around `interrupt()`.
- **Day 4, agents that ask first.** `interrupt()` inside a tool, `create_agent(checkpointer=...)`, resuming with `run_and_show()`. Static breakpoints (`interrupt_before`, `interrupt_after`) for debugging, carried on with `invoke(None, config)`.
- **Capstone: the game asks you.** A new `choices.py`: an `ask()` helper that loops until the answer is a choice, an `ask_player` tool for real decisions, and a `go` tool that asks before walking into a trap. The interrupt pauses the whole week 6 turn graph, so a question waiting when you quit is still there next time.

### Week 8: Long-term memory

- **Day 1, remembering across threads.** Checkpointer (one thread) vs store (every thread). `InMemoryStore`, namespaces as tuples, `put`, `get`, `search` (10 items unless `limit=`, no promised order, sort by `created_at`) and `delete`. `compile(store=...)` and `runtime.store`, with who the memories belong to in the context. No model on days 1 and 2.
- **Day 2, finding memories by meaning.** Embeddings, `grafholt/embeddings.py` (`EMBEDDINGS_PROVIDER`: a built-in `words` embedder with no setup, Ollama's `nomic-embed-text`, or OpenAI and compatible servers), `InMemoryStore(index=...)`, `search(query=...)` and `.score`, a minimum score, `filter=`, and which fields are embedded.
- **Day 3, choosing what to remember.** A memory node that asks the model for new facts with structured output every turn, a profile document under a fixed key that is updated in place, and memory tools with `ToolRuntime.store` in `create_agent(store=..., context_schema=...)`. Memories go into the system prompt, read fresh each call, fenced as notes (`grafholt/notes.py`: `check_note()` before saving, `notes_block()` in the prompt) against memory poisoning.
- **Day 4, long conversations.** Context windows. `trim_messages()` (`token_counter=len`, `include_system`, `start_on`, `count_tokens_approximately`), which only changes what the model is sent. Summarising into a state key, and `RemoveMessage(id=...)` (and `REMOVE_ALL_MESSAGES`) to delete old messages.
- **Capstone: characters who remember you.** A new `memory.py`: a `SqliteStore` shared by every save slot, memories per hero by name (keyed by their text, so a tool that runs again after a question saves no copy), endings remembered automatically, an innkeeper who greets each new game with what she remembers, a `remember_this` tool for the game master, and a story so far kept in the save and summarised when it grows. One hero's memories never leak into another's, and undo doesn't touch the store.

### Week 9: Streaming and async

- **Day 1, stream modes.** Generators and `yield`. A recap of `values` and `updates` from week 1, then `runtime.stream_writer()` with `stream_mode='custom'` (a no-op when nobody listens), and several modes at once with `version='v2'` parts (`type`, `data`). No model on day 1.
- **Day 2, streaming a model's words.** `stream_mode='messages'` gives `(chunk, metadata)` with no change to the node, `print(end='', flush=True)`, `metadata['langgraph_node']` to keep one node's words, skipping empty tool-call pieces, and mixing `messages` with `updates` into simple dicts for a front end.
- **Day 3, async.** `async def` nodes, `ainvoke()`, `astream()` with `async for`, `asyncio.gather()` and `asyncio.run()`. A graph with an async node needs the async methods. Never block inside `async def` (a separate demo shows `time.sleep()` undoing it all). Async generators.
- **Day 4, serving a graph on the web.** FastAPI routes, server-sent events with `EventSourceResponse` and `ServerSentEvent`, `EventSource` in a page (close it on a `done` event), `curl -N`, `TestClient` for tests, and interrupts over the web as two requests (`__interrupt__` in `updates`, then `Command(resume=...)` on the same thread).
- **Capstone: live narration.** A new `live.py` and `page.html`: an `announce` node before the game master's tools sends progress through `custom`, and one stream of the turn graph with `messages`, `custom`, `updates` and `subgraphs=True` feeds the page (words from the game master only, questions from the turn graph's own namespace). Plain `def` routes, because the SQLite checkpointer is sync. Week 7's questions become buttons, and the saves and memories are week 8's.

---

## Part 3: Launch and grow up

From here, Grafholt has players. The work looks like a real product team's.

### Week 10: Retrieval as a graph (agentic RAG)

- **Day 1, documents and vector stores.** What RAG is and why. `Document` with metadata, `InMemoryVectorStore` with `add_documents()` and `similarity_search_with_score()`, `as_retriever()`. Chunking by hand: one paragraph per chunk, with its heading in the metadata. No chat model on day 1.
- **Day 2, retrieve then answer.** `retrieve -> answer`, with the retriever in the context. Numbered, fenced sources (`SOURCES_RULE` and `<sources>`, as week 8 fenced memories), `[n]` citations, "I don't know" in the prompt, and reading citations back with `re.findall()`.
- **Day 3, grade, rewrite and retry.** A search always finds something. Grade one document at a time with structured output and `include_raw=True`, rewrite the search into its own `search` key (the question never changes), cap the searches, and give up in a node with no model call.
- **Day 4, checking answers and citations.** Citations checked by code first (free, instant), then facts by a model with a `Verdict`. One more try with the reason, then "I don't know". A path map label (`'done'`) straight to `END`.
- **Capstone: the rules expert.** A new `grafholt/rules.py` and `grafholt/rulebook.md`: the rulebook in chunks named like "The shop, rule 2", days 2 to 4 joined into one graph, progress printed with week 9's two-mode stream, and the rules cited under each answer. Learners write `split_rulebook()`, `grade` and `check`. It knows the game only through the rulebook.

### Week 11: Subgraphs and composition

- **Day 1, a graph as a node.** `add_node('name', compiled_graph)`, with shared state keys and the subgraph's own keys kept inside it. `get_graph(xray=True)`. A deliberate failure: a shared `operator.add` list doubles, fixed with `input_schema`.
- **Day 2, a state of its own.** Calling a subgraph from a node that translates in and out, and building the subgraph's own context from the parent's.
- **Day 3, saves and questions.** Only the parent gets a checkpointer. `interrupt()` inside a subgraph pauses the whole run, and `Command(resume=)` goes to the parent. A wrapper node reruns from its first line. `get_state(subgraphs=True)`, and `checkpointer=True` for a subgraph that remembers between runs.
- **Day 4, streaming and structure.** `subgraphs=True` with `version='v2'` parts, namespaces (`()` for the parent, `'name:id'` inside), filtering `'messages'` by namespace. A project made of parts: one file per subgraph, tested on its own, imports one way, translate at the edge.
- **Capstone: a game made of parts.** A new `grafholt/world.py`: a small main graph that routes a move to week 8's turn (added as a node named `play_turn`, so saves, undo and questions keep working) and a question ending in `?` to week 10's rules expert (called from a node that translates). `play()` prints the rules expert's progress from inside its subgraph. Learners write `is_question()`, `route_input()`, `ask_rules`, `build_graph()` and `play()`.

### Week 12: Multi-agent systems

- **Day 1, one agent or a team.** When multiple agents help (many tools, different instructions, parts to keep apart), and when they only add calls and time. Supervisors: a node that chooses who acts next with structured output (`include_raw=True`, fallback to done), a handover message, workers made with `create_agent(name=...)` added as nodes with edges back, and a router that caps the rounds.
- **Day 2, handoffs.** A handoff tool returns `Command(goto=agent, graph=Command.PARENT, update=...)`, carrying the agent's own tool call and the `ToolMessage`. `destinations=` on `add_node()`. Capping handoffs with a count since the user last spoke.
- **Day 3, swarm style.** An `active` key set by handoffs, a router from `START` that begins each turn with the active agent, and a checkpointer, so only the new words go in.
- **Day 4, teams of teams.** A team is a subgraph with its own private messages, called from a node that translates: a brief in, one named report out. A team can be one agent or a supervisor graph. What to share at each edge: the whole conversation, a brief and a report, or a summary.
- **Capstone: talk at the Lantern Inn.** `grafholt/cast.py`: a director (supervisor returning `Command(goto=...)`) and three regulars, Marta, Brin and Wren, each a `create_agent()` agent with a goal and handoff tools to the other two. The cast is compiled with `checkpointer=True`, so each save slot has its own inn, and called from a `talk` node that translates. world.py routes `say ...` to it, at the North Gate. No `active` key: the director chooses every time.

### Week 13: Parallelism and map-reduce

- **Day 1, parallel branches.** Fan out (several edges from one node run their targets in the same step) and fan in. Every node in a step starts from the same state. A key written in parallel needs a reducer, and a safe one gives the same result whatever the order of the writes (`keep_last` quietly loses one). Parallel nodes help when they wait, like model calls.
- **Day 2, `Send`.** A router returns a list of `Send(node, input)`, one branch per item, decided at run time. Each branch gets its own small input `TypedDict` and writes back through a reducer. The list of destinations in `add_conditional_edges()`. An empty list runs nothing, so route straight on. A model call in each branch, with a safe fallback.
- **Day 3, waiting for every branch, and limits.** Branches of uneven length make a fan in run twice. `defer=True` waits until nothing else is left to run, and a join (`add_edge([a, b], node)`) waits for a listed set. `defer` doesn't wait for a `Send` made mid-run (LangGraph 1.2), so branches go on with edges or `Command(goto=...)`. `max_concurrency` in the config, for rate limits and local models.
- **Day 4, map-reduce over big inputs.** Why long prompts hurt. Split at paragraph breaks, map with `Send` carrying an index, reduce in order, collapse again in capped rounds, with results tagged by round. Batches for many small items. Pieces fenced as data.
- **Capstone: the nightly report.** `grafholt/report.py` reads yesterday's sessions (`grafholt/yesterday.json`, ten sample sessions as the live servers would export them) and sends each one to `review_session`, where a model finds where the player got stuck and any bugs (structured output, fallback marks a session unread). Code finds rule questions the expert couldn't answer (replies starting with `rules.DONT_KNOW`) and writes the report, grouping and counting. Runs with `max_concurrency`. Learners write `unanswered()`, `review_session()`, `route_sessions()`, `build_graph()` and `nightly()`.

### Week 14: Reliability and the Functional API

- **Day 1, retries and fallbacks.** Errors that pass and errors that don't. `RetryPolicy` with `retry_on` (class, tuple or function), backoff, `max_interval` and jitter (adds up to a second). LangGraph's default `retry_on`. `runtime.execution_info.node_attempt`. `error_handler=` (its `error: NodeError` annotation is required) runs when the tries run out, for errors not retried too; it follows plain edges but not a router, so before a router it returns a `Command`. Always log the error. A backup model (`get_backup_model()`, `LLM_BACKUP_MODEL`), then plain facts from code. Provider libraries retry too.
- **Day 2, caching and timeouts.** `CachePolicy(key_func, ttl)` plus `compile(cache=InMemoryCache())` (without a cache the policy silently does nothing). The key holds exactly what the answer depends on. A cache hit shows `'__metadata__': {'cached': True}`. Never cache side effects or fresh-each-time nodes. `timeout=` only on async nodes; `NodeTimeoutError` is retried by default. Model classes' own timeouts for sync code.
- **Day 3, durable execution and side effects.** A checkpointer lets a stopped run carry on: `get_state().next`, `invoke(None, config)`. `durability='exit' | 'async' | 'sync'`, shown with a real `os._exit()` power cut and `SqliteSaver`. A node that stopped (or is retried) runs again from the top, so side effects get their own node and an idempotency key from the thread id and the job.
- **Day 4, the Functional API.** `@entrypoint(checkpointer=...)`, `@task`, futures and `.result()` (start several, then wait, to run in parallel). On resume the entrypoint reruns from the top and finished tasks return saved results, so side effects and slow work go in tasks, and call order must be steady. `previous` and `entrypoint.final(value, save)`. When to choose which API.
- **Capstone: survive anything.** `grafholt/battle.py`: a battle with the Crypt Warden (new Battles section in the rulebook). `grafholt/chaos.py` (done for you) makes trouble on purpose: `FlakyModel` fails the first calls with `ProviderDown`, and `Crashes` raises `ServerCrash` once at named places. The narrator retries, then the backup model, then plain facts. The rule look-up is cached by question. `give_loot` uses an idempotency key, and the treasury crashes once just after giving. `fight()` carries on after crashes, up to `MAX_RESTARTS`, with `durability='sync'`. Learners write `rule_key()`, `look_up_rule()`, `narrate()`, `narrate_with_backup()`, `give_loot()`, `build_graph()` and `fight()`.

### Week 15: Observability and evaluation

Local first: every lesson and test runs with no account. LangSmith is optional, with a short section each day. Two done-for-you modules: `grafholt/tracing.py` (`Tracer`, a callback handler that records spans, prints a tree and saves JSON Lines; `load_traces()`) and `grafholt/evals.py` (`evaluate(target, dataset, evaluators, repetitions)`, `pass_rates()`, `print_report()`, `print_comparison()`, `load_dataset()`/`save_dataset()`), using LangSmith's shapes: examples with `inputs` and `reference_outputs`, evaluators taking `(inputs, outputs, reference_outputs)` and returning `{'key', 'score', 'comment'}`. The course conftest gains `--evals`: tests marked `@pytest.mark.evals` call a real model and are skipped without it.

- **Day 1, tracing.** A trace is a tree of spans. Callback handlers (`BaseCallbackHandler`: `on_chain_start`, `on_chat_model_start`, `on_llm_end` with `usage_metadata`, `on_tool_start`, ...) passed in the config's `callbacks` hear every step. `run_name`, `tags`, `metadata`. Each retry attempt is its own span; an error handler shows as `__error_handler__<node>`. LangSmith via `LANGSMITH_TRACING`/`API_KEY`/`PROJECT` (read when the first run starts, after `get_model()` loads `.env`), `LANGSMITH_HIDE_INPUTS`/`OUTPUTS` for privacy. OpenTelemetry note (`LANGSMITH_TRACING_MODE=otel`). Demo: the librarian. Exercises: a `Tally` handler (model calls, tool calls, tokens); the night watch (label runs, read saved traces: slowest step, failed steps).
- **Day 2, datasets and evaluators.** Dataset, target, evaluators. Examples from real traces, failures and by hand; leave out failed runs, unknown answers and repeats. Code evaluators first; test your evaluators. Evals give rates. LangSmith `create_dataset`/`create_examples`/`evaluate`. Demo: the riddle contest. Exercises: a dataset from the librarian's saved visits; `names_the_shelf` and `one_sentence`.
- **Day 3, judges and trajectories.** LLM-as-judge: one yes/no question per evaluator, reasoning before verdict, fence what's judged, `include_raw` fallback, calibrate against hand labels; judges' habits. Closures make evaluators that hold a model. Trajectories from `tool_calls`: exact, any order, in order with extras, nothing extra. `openevals`/`agentevals` mentioned, not installed. Demos: the judge, the quartermaster. Exercises: the kind judge (`make_kindness_judge`, `agreement`); the postmaster (`tools_called`, `follows_the_steps`, `no_extra_tools`).
- **Day 4, comparing and CI.** `repetitions`, comparing one change at a time, is the gap real, what to compare. Bars per evaluator (100% for safety rules), exit code 1, `@pytest.mark.evals` and `--evals`, a GitHub Actions example with secrets. LangSmith experiments. Demo: the contest (two prompts). Exercises: the bake-off (`make_target`, `pick_winner`); the gate (`check_the_herald`, `failures`) plus an eval test.
- **Capstone: prove it plays fair.** `grafholt/fair_play.py` with `fair_play_turns.json` (five turns, four impossible: no potion, too little gold, locked door, no torch; one possible) and `fair_play_rules.json` (five questions, one the rulebook can't answer). It runs week 5's game master tools with any prompt (`TurnContext`) and week 10's rules expert. Learners write `cites_the_right_rule` (code), `acted_through_tools` (trajectory), `make_honesty_judge` (reply vs the game's log) and `check_game_master()`. Done for you: `ask_judge`, the character judge, targets, `failures` and `main()`, which compares the fair prompt with `BROKEN_PROMPT` (a game master who never says no) and exits 1 if the fair one fails or the broken one gets through. The judge is `get_backup_model()`.

### Week 16: Deployment

Local first: days 1 to 3 and the capstone run on `langgraph dev` (in memory, no account). Day 4's containers use open-source parts and any Docker-compatible tool (Docker Desktop, Rancher Desktop, Podman, Lima/Colima). `langgraph up`, LangSmith Deployment and Studio are mentioned as optional next steps. The course conftest gains `fake_client`: a stand-in for the server and the SDK's sync client that runs real graphs with an `InMemorySaver` and `InMemoryStore`, sends results through JSON, can run graphs as a player (`user=`), and has `crons.fire()` to run a cron at once.

- **Day 1, from graph to server.** Why a server. `langgraph.json` (`dependencies`, `graphs`, `env`), `langgraph dev --no-browser`, `/docs`. Server graphs have no checkpointer and make their own model (`make_graph()` factories). `get_sync_client`, `assistants.search`, `threads.create`, `runs.wait`, `threads.get_state`. Everything is JSON. Where it runs; Studio. Demo: the town crier. Exercises: serve the baker (`make_graph` + `langgraph.json`); order from her (`open_tab`, `place_order`, `orders_so_far`).
- **Day 2, assistants, threads and streaming.** Assistants as a graph plus context; search before create. Thread metadata and `threads.search`. `runs.stream` with `values`, `updates`, `messages-tuple`. Double-texting with `multitask_strategy` (enqueue, reject, interrupt, rollback). Demo: the two voices. Exercises: the guest book (`thread_for`, `visit`); the bard (`assistant_for`, `sing` streaming).
- **Day 3, background runs, crons and interrupts.** `runs.create`/`get`/`join` on a thread. Cron syntax, UTC and `timezone=`, `end_time=`, search before create (`crons.search` needs the assistant id). The server's store from graphs and clients. `interrupt()` over the API: `__interrupt__`, `get_state` tasks, `command={'resume': ...}`. Demos: the night shift, the shopkeeper. Exercises: the dawn bake (background run, cron, store); the ferryman (`cross`, `waiting_question`).
- **Day 4, player keys and your own server.** `Auth`, `@auth.authenticate` on the `x-player-key` header (401), `@auth.on.threads` owner metadata + filter, keys in `PLAYER_KEYS` in `.env`. Three ways to host. Containers, images, compose, volumes; which container tool. A FastAPI app with `PostgresSaver`, `0.0.0.0`, secrets from the environment, pinned requirements. Demos: the two players; the guest book in compose. Exercises: the gatekeeper (auth); the treasury (FastAPI endpoints, tested with `TestClient` and `InMemorySaver`, run in compose).
- **Capstone: Grafholt goes live.** `langgraph.json` at the repo root serves `game` (play_turn -> check_quest -> record_session), `daily_quest` (cron, posts to the store) and `nightly_report` (background run, week 13's `nightly()` over sessions in the store), with `grafholt/keys.py` (players read only the quests from the store). Learners write `play_turn`, `check_quest`, `record_session` (player from `langgraph_auth_user_id`) in `grafholt/server.py`, and `save_for`, `play_online` (`reject`), `schedule_daily_quest`, `nightly_report` in `grafholt/online.py`, the terminal client.

---

## Expert challenges

No lessons. Each is a folder in `expert_challenges/` with a brief (README.md), a `data/` folder, a `starter/` folder (a done-for-you `kit.py` with the data access and the schemas, and stub files with the names the tests import), acceptance tests, and a reference solution in `solutions/`. Pick two. Expect 2 to 3 weeks each.

The design is the learner's, except one rule: the model is asked only for the kit's schemas, with `with_structured_output()`. The course conftest gains `challenge` (imports from `starter/`, or `solutions/` with `--solutions`) and `scripted_model`, a fake that answers each call by the schema it asks for and the text it's sent, so the tests work whatever graph the learner builds. Each challenge also has an eval, run with `--evals`, against a real model.

### A. Deep research agent

Researches Grafholt's archives (twelve documents in `data/library/`, with a false song and two sources that disagree on the North Gate's year) and writes a cited report.

- A plan of sub-questions (`Plan`), approved or replaced by a person through an interrupt.
- Researchers in parallel with `Send`: `search`, a `ReadingList` the model chooses, `read`, then `Findings`.
- A `Reflection` loop for gaps, contradictions and follow-ups, up to `max_rounds`.
- A token budget (`count_tokens`, `WRAP_UP_SHARE`), with a graceful early write-up.
- Every claim cites a document that was read; bad citations and bad drafts are handled.
- Evals in `evals.py`: citation precision, coverage and accuracy, plus a real-model eval on `data/eval_questions.json`.

### B. Incident response agent

On call for Grafholt's live servers (from week 16): three incidents in `data/incidents/` (a bad deploy, a connection leak from a cron, a rate limit from a config change), each with an answer key.

- A `Sandbox` with read-only commands; commands that change things raise `NotAllowed` without approval.
- `Hypotheses` with checks, in a loop until confident or `max_steps`.
- `Diagnosis`, then a `FixProposal` shown to a person through an interrupt; only the approved command runs.
- Survives a restart (`Sandbox(crash_at=...)`): a new graph on the same checkpointer carries on.
- A timeline of `TimelineEvent`s, and a `Postmortem` draft.
- A real-model eval scored with `grade()` against the known root causes.

### C. Claims pipeline

Grafholt Mutual's daily batch: thirty claims as forms, letters and notes, with policies, claim history and an answer key.

- Map-reduce over the batch with `Send`.
- `ClaimFields` extraction, rule validation, and self-correcting re-reads up to `MAX_RETRIES`.
- A separate fraud agent (`FraudCheck`) that sees the claimant's history.
- Confidence and fraud send claims to one human review interrupt; people's decisions are applied.
- Throughput and 95% accuracy targets in the tests, and a full audit trail on every `Decision`.
