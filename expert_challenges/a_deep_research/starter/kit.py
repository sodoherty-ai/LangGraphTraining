"""The research kit: done for you. Don't change this file.

It has the library your researchers search and read, the schemas your
graph asks the model for, a way to count tokens, and the final report.

    library = Library()
    hits = library.search('Who paid to seal the crypt?')
    document = library.read(hits[0].doc_id)
"""

import re
import threading
from pathlib import Path

from pydantic import BaseModel, Field

LIBRARY_FOLDER = Path(__file__).resolve().parent.parent / 'data' / 'library'

# Words too common to help a search.
STOP_WORDS = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'did', 'do', 'for', 'from', 'how', 'in',
    'is', 'it', 'of', 'on', 'or', 'the', 'to', 'was', 'were', 'what', 'when', 'who', 'why',
    'with', 'which', 'its', 'their', 'that', 'this', 'there',
}  # fmt: skip


# ---------- The library ----------


class SearchHit(BaseModel):
    doc_id: str
    title: str
    snippet: str
    score: int


class Document(BaseModel):
    doc_id: str
    title: str
    text: str


def words_in(text: str) -> list[str]:
    """The words of a text that matter for a search, in lower case."""
    return [word for word in re.findall(r'[a-z0-9]+', text.lower()) if word not in STOP_WORDS]


class Library:
    """The archives of Grafholt: a dozen old documents, some useful, some
    not, and two that disagree. Every read is noted in .reads, so you can
    check a report only cites documents someone actually read."""

    def __init__(self, folder: Path = LIBRARY_FOLDER):
        self.documents = {}
        for path in sorted(folder.glob('*.md')):
            text = path.read_text()
            title = text.splitlines()[0].lstrip('# ').strip()
            self.documents[path.stem] = Document(doc_id=path.stem, title=title, text=text)

        self.reads: list[str] = []
        self._lock = threading.Lock()

    def search(self, query: str, limit: int = 4) -> list[SearchHit]:
        """The documents that best match the query's words, best first."""
        wanted = set(words_in(query))
        hits = []
        for document in self.documents.values():
            score = sum(1 for word in words_in(document.text) if word in wanted)
            if score:
                hits.append(
                    SearchHit(
                        doc_id=document.doc_id,
                        title=document.title,
                        snippet=_best_sentence(document.text, wanted),
                        score=score,
                    )
                )

        hits.sort(key=lambda hit: (-hit.score, hit.doc_id))
        return hits[:limit]

    def read(self, doc_id: str) -> Document:
        """One whole document. Raises KeyError for a doc_id that isn't here."""
        document = self.documents[doc_id]
        with self._lock:
            self.reads.append(doc_id)

        return document


def _best_sentence(text: str, wanted: set[str]) -> str:
    sentences = re.split(r'(?<=[.!?])\s+|\n+', text)
    return max(sentences, key=lambda sentence: len(wanted & set(words_in(sentence)))).strip()


# ---------- Tokens ----------


def count_tokens(text: str) -> int:
    """Roughly how many tokens a text is: about four characters each. Count
    the text you send, and the reply."""
    return max(1, len(text) // 4)


# Stop researching when less than this share of the budget is left, so the
# write-up always has enough.
WRAP_UP_SHARE = 0.25


# ---------- What you ask the model for ----------
#
# Ask for these with model.with_structured_output(Plan), and so on. The
# tests answer by the schema you ask for, so use these, as they are.


class Plan(BaseModel):
    """The research plan: the question broken into smaller questions."""

    sub_questions: list[str] = Field(description='Three to five questions, each answerable alone')


class ReadingList(BaseModel):
    """Which search results are worth reading in full."""

    doc_ids: list[str] = Field(description='The doc_ids to read, most useful first')


class Claim(BaseModel):
    """One thing the documents say, and the doc_ids of the documents that say it."""

    text: str
    sources: list[str] = Field(description='The doc_ids of the documents that support it')


class Findings(BaseModel):
    """What the documents say about one sub-question."""

    claims: list[Claim]


class Reflection(BaseModel):
    """A look over everything found so far."""

    gaps: list[str] = Field(description='What the question needs that nothing found answers')
    contradictions: list[str] = Field(description='Where two sources disagree, and which ones')
    follow_ups: list[str] = Field(description='New sub-questions worth researching, if any')


class Section(BaseModel):
    heading: str
    claims: list[Claim]


class Draft(BaseModel):
    """The written report, before your code checks it."""

    title: str
    summary: str
    sections: list[Section]


# ---------- The final report ----------


class ResearchReport(BaseModel):
    """What your graph hands back, in the state's report key."""

    question: str
    title: str
    summary: str
    sections: list[Section]
    contradictions: list[str] = []
    gaps: list[str] = []
    stopped_early: bool = False


def to_markdown(report: ResearchReport) -> str:
    """The report as Markdown, with numbered sources at the end."""
    numbers: dict[str, int] = {}
    lines = [f'# {report.title}', '', report.summary, '']
    for section in report.sections:
        lines += [f'## {section.heading}', '']
        for claim in section.claims:
            marks = ''.join(
                f'[{numbers.setdefault(source, len(numbers) + 1)}]' for source in claim.sources
            )
            lines.append(f'- {claim.text} {marks}')

        lines.append('')

    for heading, items in (
        ('Where sources disagree', report.contradictions),
        ('Still unknown', report.gaps),
    ):
        if items:
            lines += [f'## {heading}', ''] + [f'- {item}' for item in items] + ['']

    if report.stopped_early:
        lines += ['_The research budget ran out, so this report may be incomplete._', '']

    lines += ['## Sources', ''] + [f'{number}. {doc_id}' for doc_id, number in numbers.items()]
    return '\n'.join(lines)
