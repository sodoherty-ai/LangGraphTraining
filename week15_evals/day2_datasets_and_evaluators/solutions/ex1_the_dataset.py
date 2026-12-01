"""Day 2, exercise 1: a dataset from real visits.

Yesterday's librarian saved her visits as traces. Here are six of them,
in library_visits.jsonl, next to this file. Turn them into a dataset of
test cases: each visitor's question, and the shelf the find_book tool
gave, which is the right answer because code worked it out.

Not every visit makes a good test case. Leave out visits that failed,
visits where the librarian never looked the book up, and questions
that are already in the dataset.

No model needed. Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_dataset.py
"""

from pathlib import Path

from grafholt.evals import save_dataset
from grafholt.tracing import load_traces

HERE = Path(__file__).parent  # the folder this file is in
VISITS = HERE / 'library_visits.jsonl'
DATASET = HERE / 'library_dataset.json'


def question_of(record: dict) -> str:
    """The visitor's question in one saved visit. record['inputs'] is
    what the visit started with: {'messages': [...]}, and each message
    is a dict with a 'text'. Return the text of the first message."""
    return record['inputs']['messages'][0]['text']


def shelf_of(record: dict) -> str | None:
    """What the find_book tool said in one saved visit. Look through
    record['spans'] for the first span whose 'kind' is 'tool' and whose
    'name' is 'find_book', and return its 'outputs'. If there's no such
    span, return None."""
    for span in record['spans']:
        if span['kind'] == 'tool' and span['name'] == 'find_book':
            return span['outputs']

    return None


def failed(record: dict) -> bool:
    """Done for you. True if any step of the visit failed."""
    return any(span['error'] for span in record['spans'])


def build_dataset(records: list[dict]) -> list[dict]:
    """Turn saved visits into a dataset. For each record, skip it if it
    failed(), if shelf_of() is None, or if its question is already in
    the dataset. Otherwise add an example:
        {'inputs': {'question': the question},
         'reference_outputs': {'shelf': the shelf}}"""
    dataset = []
    questions = set()
    for record in records:
        shelf = shelf_of(record)
        question = question_of(record)
        if failed(record) or shelf is None or question in questions:
            continue

        questions.add(question)
        dataset.append({'inputs': {'question': question}, 'reference_outputs': {'shelf': shelf}})

    return dataset


def main() -> None:
    records = load_traces(VISITS)
    dataset = build_dataset(records)
    save_dataset(dataset, DATASET)
    for example in dataset:
        print(f'{example["inputs"]["question"]} -> {example["reference_outputs"]["shelf"]}')

    print(f'\nKept {len(dataset)} of {len(records)} visits, in {DATASET.name}.')


if __name__ == '__main__':
    main()
