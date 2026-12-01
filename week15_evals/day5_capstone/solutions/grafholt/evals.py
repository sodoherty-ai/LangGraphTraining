"""Run a dataset through your app, and score every answer.

You don't need to change this file. Week 15, day 2 walks through how it
works. A dataset is a list of examples, each a dict with 'inputs' and
'reference_outputs'. A target is a function that takes an example's
inputs and returns your app's outputs, both dicts. An evaluator is a
function that scores one answer:

    def says_the_answer(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
        found = reference_outputs['answer'] in outputs['reply'].lower()
        return {'key': 'says_the_answer', 'score': found, 'comment': ''}

Then:

    from grafholt.evals import evaluate, print_report

    results = evaluate(target, dataset, [says_the_answer])
    print_report(results)

LangSmith's evaluate() takes the same targets and evaluators: see week
15, day 2. This file is the local version, so you can run evals without
an account.
"""

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

PREVIEW = 60  # how many characters of each input and output to show

Target = Callable[[dict], dict]
Evaluator = Callable[..., dict]


def load_dataset(path: str | Path) -> list[dict]:
    """Read a dataset: a JSON file holding a list of examples."""
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save_dataset(dataset: list[dict], path: str | Path) -> None:
    """Write a dataset to a JSON file, one example to a few lines."""
    Path(path).write_text(json.dumps(dataset, indent=2, ensure_ascii=False) + '\n', 'utf-8')


def as_number(score: Any) -> float:
    """A score as a number: True is 1, False is 0, and a number stays itself."""
    return float(score)


def run_evaluator(evaluator: Evaluator, inputs: dict, outputs: dict, reference: dict) -> dict:
    """Run one evaluator on one answer. An evaluator that fails scores 0,
    with the error as its comment, so one bad evaluator can't stop the rest."""
    name = getattr(evaluator, '__name__', 'evaluator')
    try:
        score = evaluator(inputs=inputs, outputs=outputs, reference_outputs=reference)
    except Exception as error:
        return {'key': name, 'score': 0.0, 'comment': f'{type(error).__name__}: {error}'}

    return {
        'key': score.get('key', name),
        'score': as_number(score.get('score', 0)),
        'comment': score.get('comment', ''),
    }


def evaluate(
    target: Target, dataset: list[dict], evaluators: list[Evaluator], repetitions: int = 1
) -> list[dict]:
    """Run every example through the target, as many times as repetitions
    says, and score each answer with every evaluator. Returns one result
    for each run: the example, the outputs, the scores, how many seconds
    the target took, and any error."""
    results = []
    for example in dataset:
        inputs = example['inputs']
        reference = example.get('reference_outputs', {})
        for _ in range(repetitions):
            # A target that fails gets no outputs, and every evaluator scores it 0.
            started = time.monotonic()
            try:
                outputs = target(inputs)
                error = ''
            except Exception as failure:
                outputs = {}
                error = f'{type(failure).__name__}: {failure}'

            seconds = time.monotonic() - started

            if error:
                scores = [
                    {'key': getattr(each, '__name__', 'evaluator'), 'score': 0.0, 'comment': error}
                    for each in evaluators
                ]
            else:
                scores = [run_evaluator(each, inputs, outputs, reference) for each in evaluators]

            results.append(
                {
                    'inputs': inputs,
                    'reference_outputs': reference,
                    'outputs': outputs,
                    'scores': scores,
                    'seconds': seconds,
                    'error': error,
                }
            )

    return results


def pass_rates(results: list[dict]) -> dict[str, float]:
    """The average score of each evaluator, over every result, from 0 to 1."""
    totals: dict[str, list[float]] = {}
    for result in results:
        for score in result['scores']:
            totals.setdefault(score['key'], []).append(score['score'])

    return {key: sum(scores) / len(scores) for key, scores in totals.items()}


def short(value: Any) -> str:
    """A short, one-line look at some inputs or outputs."""
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= PREVIEW else text[: PREVIEW - 3] + '...'


def score_mark(score: float) -> str:
    """'pass' for a full score, 'FAIL' for none, and the number for anything between."""
    if score >= 1:
        return 'pass'

    if score <= 0:
        return 'FAIL'

    return f'{score:.2f}'


def print_report(results: list[dict]) -> None:
    """Print each result, with a mark for every score, then each
    evaluator's pass rate. A score below 1 shows its comment."""
    for number, result in enumerate(results, start=1):
        print(f'{number}. in:  {short(result["inputs"])}')
        print(f'   out: {short(result["outputs"])}')
        for score in result['scores']:
            mark = score_mark(score['score'])
            comment = f' ({score["comment"]})' if score['score'] < 1 and score['comment'] else ''
            print(f'   {mark}  {score["key"]}{comment}')

    print()
    for key, rate in pass_rates(results).items():
        print(f'{key}: {rate:.0%}')


def average_seconds(results: list[dict]) -> float:
    """How long the target took for each run, on average."""
    return sum(result['seconds'] for result in results) / len(results)


def print_comparison(runs: dict[str, list[dict]]) -> None:
    """Print a table comparing several runs of the same dataset: one
    column for each run, one row for each evaluator's pass rate, and a
    last row for the average seconds. runs maps each run's name to the
    results evaluate() returned."""
    rates = {name: pass_rates(results) for name, results in runs.items()}
    keys = list(next(iter(rates.values())))
    width = max(len(key) for key in [*keys, 'seconds'])
    print(' ' * width + ''.join(f'{name:>14}' for name in runs))
    for key in keys:
        cells = ''.join(f'{rates[name].get(key, 0):>14.0%}' for name in runs)
        print(f'{key:<{width}}{cells}')

    cells = ''.join(f'{average_seconds(results):>13.1f}s' for results in runs.values())
    print(f'{"seconds":<{width}}{cells}')
