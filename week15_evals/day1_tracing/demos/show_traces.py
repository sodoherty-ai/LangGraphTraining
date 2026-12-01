"""Day 1 demo: show the saved traces.

Run it from this day's folder, after the_librarian.py has saved some:
    uv run demos/show_traces.py

traces.jsonl keeps each visit on one long line, which is handy for code
and hard on the eyes. This reads the visits back and shows each one as
an indented tree again, with the visitor's question and the full answer.
"""

from pathlib import Path

from grafholt.tracing import Tracer, load_traces

TRACE_FILE = 'traces.jsonl'


def main() -> None:
    if not Path(TRACE_FILE).exists():
        print(f'No {TRACE_FILE} yet. Run demos/the_librarian.py first.')
        return

    for record in load_traces(TRACE_FILE):
        messages = record['inputs']['messages']
        print(f'Metadata: {record["metadata"]}')
        print(f'Asked: {messages[0]["text"]}')

        # Tracer.from_saved() puts the saved spans back in a tracer, so it can print them.
        Tracer.from_saved(record).print_tree()

        if record['outputs']:
            print(f'Answer: {record["outputs"]["messages"][-1]["text"]}')

        print()


if __name__ == '__main__':
    main()
