# Week 1 capstone: Helpdesk v0.1, rule-based triage

Northwind Goods gets a few hundred support messages a day. Before any AI gets involved, someone needs to sort them: which order is this about, what kind of problem is it, and how urgent is it?

This week you build that sorter as a LangGraph graph, with plain Python rules. In week 4 an LLM replaces the rules, and the graph around it stays the same. That is the point: the graph is the structure, and the nodes are swappable parts.

You work in `helpdesk/triage.py` at the root of the repo. The state class and function signatures are already there.

## The graph

```mermaid
graph LR
    START([START]) --> normalise --> extract_order_id --> classify --> prioritise --> END([END])
```

Node names must match exactly. The tests check the shape of the graph.

## State

```python
class TicketState(TypedDict, total=False):
    message: str            # what the customer typed, untouched
    text: str               # normalised copy used by the rules
    order_id: str | None
    category: Literal["billing", "technical", "general"]
    priority: Literal["low", "normal", "high"]
```

The caller only supplies `message`. The nodes fill in everything else.

## Rules

### normalise

Set `text` to `message` in lowercase, with every run of whitespace collapsed to one space and the ends stripped. Leave `message` alone.

### extract_order_id

Order numbers are 4 to 6 digits. A number only counts as an order number when it comes straight after one of:

- `order`, as in `order 1042` or `order1042`
- `order #`, as in `order #1042`
- `order number` or `order no` or `order no.`, as in `order number 1042`
- `#` on its own, as in `#1042`

Spaces between the prefix and the digits are allowed. If there are several, take the first. If there are none, set `order_id` to `None`. Store it as a string of digits, without the `#`.

Watch out for: `since 2024` (not an order number), `order 12` (too short), `order 1234567` (too long, so no match at all, not `123456`).

### classify

Look for keywords as **whole words or phrases**. `app` must not match `happy` or `approved`.

| Category | Keywords |
|---|---|
| billing | refund, charge, charged, invoice, payment, paid, billing, bill, price |
| technical | error, crash, crashed, crashes, login, log in, password, app, website, bug, broken, not working |

If any billing keyword appears, it's `billing`, even when technical keywords appear too (money problems go first). Otherwise, if any technical keyword appears, it's `technical`. Otherwise it's `general`.

### prioritise

1. If the text contains any of `urgent`, `asap`, `immediately`, `emergency`, `right now` (whole words again), priority is `high`.
2. Otherwise, `general` tickets are `low`.
3. Everything else is `normal`.

## Public API

```python
from helpdesk.triage import build_graph, triage

build_graph()                        # returns the compiled graph
triage("Where is order #1042?")      # returns the final TicketState dict
```

## Done when

```bash
uv run pytest week01_graphs_without_llm -k capstone
```

passes. There are 32 tests.

## Hints

<details>
<summary>Hint 1: matching whole words</summary>

`re.search(rf"\b{re.escape(word)}\b", text)` matches `word` only at word boundaries. It works for phrases like `log in` too.
</details>

<details>
<summary>Hint 2: the order number regex</summary>

Build it in two halves joined with `|`: one half for the `order...` prefixes and one for a bare `#`. Put the digits group after both. End with `\b` so a 7-digit number can't match its first 6 digits.
</details>

<details>
<summary>Hint 3: compiling once</summary>

Compiling a graph isn't free. Build it once at module level (`graph = build_graph()`) and have `triage()` reuse it.
</details>

## Stretch goals (not tested)

1. Add `helpdesk/__main__.py` so `uv run python -m helpdesk "order #1042 never arrived"` prints the triage result.
2. Write the graph's Mermaid diagram to `helpdesk/GRAPH.md`, as in demo 3.
3. Use `stream(..., stream_mode="updates")` to print what each node decided. You'll use this kind of output for debugging all course.

The reference version is in `solutions/capstone/helpdesk/`. Try to finish without it. If you get stuck, compare your tests' output against it with `uv run pytest week01_graphs_without_llm -k capstone --solutions`.
