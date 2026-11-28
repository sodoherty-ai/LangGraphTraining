# Day 2: Approve, edit or reject

**Today:** letting a person check what the graph is about to do, and approve it, change it, or stop it.
**Time:** about 45 minutes.

**Before you start:** open a terminal in this day's folder. Every command on this page runs from there.

```bash
cd week07_human_in_the_loop/day2_approve_edit_reject
```

Yesterday the graph asked a question and used the answer. The most common reason to pause, though, is a **review**: the graph has prepared something, like a message to send, a payment, or a change to a file, and a person should look at it before it happens. They might say yes, fix it first, or say no.

---

## Learn: a review node

**Open `demos/royal_decree.py` in your editor.** Run it:

```bash
uv run demos/royal_decree.py
```

```
The queen reads: By order of the queen, taxes are due on the first of the month.
She says:        {'action': 'approve'}
Read out in the square: By order of the queen, taxes are due on the first of the month.

The queen reads: By order of the queen, there shall be a feast for the nobles.
She says:        {'action': 'edit', 'text': 'By order of the queen, a feast for everyone.'}
Read out in the square: By order of the queen, a feast for everyone.

The queen reads: By order of the queen, all dragons must be kept on a lead.
She says:        {'action': 'reject', 'reason': 'we have no dragons'}
Torn up: we have no dragons
```

Three decrees, each on its own thread, get three different answers. The numbered comments match these points:

1. **Show the reviewer everything they need to decide.** The interrupt's value is a dict: the question, the draft itself, and the actions they can choose. Whoever shows it to a person (a terminal, a web page, a chat app) reads that dict.
2. **The answer is a dict too.** Its `'action'` says what to do, and any extra keys carry what goes with it: the new text for an edit, the reason for a reject.
3. **`review` returns a `Command`**, as in week 3, because it changes the state and chooses the next node at the same time. So it has no edges out of it in `build_graph()`.
4. **An edit replaces the draft** with the reviewer's words, then carries on as if it were approved.
5. **The action comes after the review.** `proclaim` is a node of its own, after `review`. Until the queen answers, the graph is paused before it, so a decree can never be read out without her say.

The shape is always the same: **prepare, review, act**. Prepare and act are ordinary nodes. Review is the one that pauses.

```mermaid
graph TD
    START([START]) --> write_decree
    write_decree --> review
    review -.->|approve or edit| proclaim
    review -.->|reject| tear_up
    proclaim --> END([END])
    tear_up --> END
```

## Do: exercise 1, the quartermaster

**Open `exercises/ex1_the_quartermaster.py`.** Soldiers ask for supplies, and nothing leaves the store until the captain says so. The graph is built. Write `review`, which asks the captain and sends the supplies or refuses.

```bash
uv run pytest -k ex1
```

Then play the captain:

```bash
uv run exercises/ex1_the_quartermaster.py
```

## Learn: sending it back

Sometimes the reviewer doesn't want to rewrite the draft themselves. They want to say what's wrong and let the graph try again. That's a third kind of answer: **send it back with a note**.

The review node goes back to the node that prepared the draft, with the note in the state. The new draft goes to review again, and the graph pauses again. It's a loop, like the ones in week 3, with a person deciding when it ends:

```mermaid
graph TD
    START([START]) --> draft
    draft --> review
    review -.->|approve or edit| act
    review -.->|send back, with a note| draft
    act --> END([END])
```

Each time round, the run stops at `review`, and each `Command(resume=...)` carries it on to the next stop. A program that shows the questions to a person keeps going until there's no `'__interrupt__'` in the result:

```python
result = graph.invoke(start, config)
while '__interrupt__' in result:
    answer = ask_the_person(result['__interrupt__'][0].value)
    result = graph.invoke(Command(resume=answer), config)
```

From day 4 on, the thing being reviewed is often a model's work: a reply, a plan, a tool it wants to use. This is how a person stays in charge of what it actually does.

## Do: exercise 2, the herald

**Open `exercises/ex2_the_herald.py`.** The herald drafts an announcement, and the mayor can approve it, edit it, or send it back with a note. Write `review`, then `build_graph()`.

```bash
uv run pytest -k ex2
```

Then be the mayor:

```bash
uv run exercises/ex2_the_herald.py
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

1. A review pauses the graph before something happens, so a person can approve it, edit it or reject it.
2. The shape is prepare, review, act. The act is its own node after the review, so it can't happen without an answer.
3. The interrupt's value and the resume answer can both be dicts: show what's proposed, and say what to do with it.
4. The review node returns a `Command`, to update the state and choose the next node in one go.
5. Sending a draft back with a note makes a loop that pauses on every round, until the person is happy.

**Tomorrow:** asking until the answer makes sense, and the rules for code that runs again after a resume.
