"""Expert challenge A: evals for the research agent. A reference solution.

Three scores, each from 0 to 1, that need no model to work out. The
evals in tests/ run the agent on data/eval_questions.json and use them.
"""

from kit import Library, ResearchReport


def all_claims(report: ResearchReport) -> list:
    return [claim for section in report.sections for claim in section.claims]


def mentions(text: str, keywords: list[str]) -> bool:
    """True if the text has every keyword, in any case."""
    lowered = text.lower()
    return all(keyword.lower() in lowered for keyword in keywords)


def citation_precision(report: ResearchReport, library: Library) -> float:
    """The share of claims whose every source is a document that was read.
    A claim with no sources counts as wrong. A report with no claims scores 0."""
    claims = all_claims(report)
    if not claims:
        return 0.0

    read = set(library.reads)
    good = [claim for claim in claims if claim.sources and set(claim.sources) <= read]
    return len(good) / len(claims)


def coverage(report: ResearchReport, expected_points: list[list[str]]) -> float:
    """The share of expected points that some claim, or the summary, makes.
    Each point is a list of keywords that must all appear together."""
    if not expected_points:
        return 1.0

    texts = [report.summary] + [claim.text for claim in all_claims(report)]
    found = [point for point in expected_points if any(mentions(text, point) for text in texts)]
    return len(found) / len(expected_points)


def accuracy(report: ResearchReport, false_statements: list[list[str]]) -> float:
    """The share of claims that make none of the known false statements."""
    claims = all_claims(report)
    if not claims:
        return 1.0

    wrong = [
        claim
        for claim in claims
        if any(mentions(claim.text, statement) for statement in false_statements)
    ]
    return 1 - len(wrong) / len(claims)
