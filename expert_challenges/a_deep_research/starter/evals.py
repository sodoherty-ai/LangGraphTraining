"""Expert challenge A: evals for your research agent. Yours to build.

Three scores, each from 0 to 1, that need no model to work out. The
README's brief says what each one measures, and the tests check them.
"""


def citation_precision(report, library) -> float:
    """The share of claims whose every source is a document that was read."""
    raise NotImplementedError


def coverage(report, expected_points) -> float:
    """The share of expected points that some claim, or the summary, makes."""
    raise NotImplementedError


def accuracy(report, false_statements) -> float:
    """The share of claims that make none of the known false statements."""
    raise NotImplementedError
