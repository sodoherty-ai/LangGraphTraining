"""The research kit: done for you. Don't change this file.

It has two libraries your researchers can search and read, the schemas
your graph asks the model for, a way to count tokens, and the report.

    library = Wikipedia()                 # live, over the internet
    library = RecordedLibrary()           # offline: articles saved in data/articles
    hits = library.search('Why did the Tacoma Narrows Bridge fall?')
    article = library.read(hits[0].doc_id)

To save live articles for offline use, from the challenge's folder:

    uv run starter/kit.py "Tay Bridge disaster" "Thomas Bouch"
"""

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field

ARTICLES_FOLDER = Path(__file__).resolve().parent.parent / 'data' / 'articles'
WIKIPEDIA_API = 'https://en.wikipedia.org/w/api.php'

# Wikipedia asks every program that calls it to say what it is, and how to
# reach whoever runs it. Put your email or web page in WIKIPEDIA_CONTACT in
# your .env.
USER_AGENT = 'LangGraphCourseResearchAgent/1.0'

# Be polite to Wikipedia: one call at a time, and wait and try again when it
# says to slow down.
MAX_TRIES = 4

# Words too common to help a search.
STOP_WORDS = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'did', 'do', 'for', 'from', 'how', 'in',
    'is', 'it', 'of', 'on', 'or', 'the', 'to', 'was', 'were', 'what', 'when', 'who', 'why',
    'with', 'which', 'its', 'their', 'that', 'this', 'there',
}  # fmt: skip


# ---------- The libraries ----------


class SearchHit(BaseModel):
    doc_id: str = Field(description="The article's title. Pass it to read().")
    title: str
    snippet: str


class Document(BaseModel):
    doc_id: str
    title: str
    url: str
    text: str


def words_in(text: str) -> list[str]:
    """The words of a text that matter for a search, in lower case."""
    return [word for word in re.findall(r'[a-z0-9]+', text.lower()) if word not in STOP_WORDS]


class Library:
    """What both libraries share. Every read is noted in .reads, so you can
    check a report only cites articles someone actually read. Reads are
    safe from many researchers at once."""

    def __init__(self):
        self.reads: list[str] = []
        self._lock = threading.Lock()

    def search(self, query: str, limit: int = 4) -> list[SearchHit]:
        """The articles that best match the query, best first."""
        raise NotImplementedError

    def read(self, doc_id: str) -> Document:
        """One whole article. Raises KeyError for a doc_id it can't find."""
        document = self._fetch(doc_id)
        with self._lock:
            self.reads.append(document.doc_id)

        return document

    def url_of(self, doc_id: str) -> str:
        """Where an article lives on the web, without counting it as read."""
        try:
            return self._fetch(doc_id).url
        except KeyError:
            return ''

    def _fetch(self, doc_id: str) -> Document:
        raise NotImplementedError


class RecordedLibrary(Library):
    """Articles saved earlier, in data/articles: the same answers every
    time, with no internet. The tests and the evals use it."""

    def __init__(self, folder: Path = ARTICLES_FOLDER):
        super().__init__()
        self.documents: dict[str, Document] = {}
        for path in sorted(Path(folder).glob('*.md')):
            document = _from_markdown(path.read_text())
            self.documents[document.doc_id] = document

    def search(self, query: str, limit: int = 4) -> list[SearchHit]:
        wanted = set(words_in(query))
        scored = []
        for document in self.documents.values():
            words = words_in(document.title + ' ' + document.text)

            # Each query word counts, but only up to five times, so a long
            # article can't win on one common word.
            score = sum(min(words.count(word), 5) for word in wanted)
            if score:
                scored.append((score, document))

        scored.sort(key=lambda pair: (-pair[0], pair[1].doc_id))
        return [
            SearchHit(
                doc_id=document.doc_id,
                title=document.title,
                snippet=_best_sentence(document.text, wanted),
            )
            for _score, document in scored[:limit]
        ]

    def _fetch(self, doc_id: str) -> Document:
        return self.documents[doc_id]


class Wikipedia(Library):
    """The real English Wikipedia, searched and read over the internet.
    Pass save_to a folder to keep a copy of every article read, for a
    RecordedLibrary to use later."""

    def __init__(self, save_to: Path | None = None, timeout: float = 20):
        super().__init__()
        self.save_to = Path(save_to) if save_to else None
        self.timeout = timeout
        self._cache: dict[str, Document] = {}
        self._searches: dict[tuple[str, int], list[SearchHit]] = {}
        self._cache_lock = threading.Lock()
        self._one_at_a_time = threading.Lock()

    def search(self, query: str, limit: int = 4) -> list[SearchHit]:
        with self._cache_lock:
            if (query, limit) in self._searches:
                return self._searches[(query, limit)]

        answer = self._call(
            {'action': 'query', 'list': 'search', 'srsearch': query, 'srlimit': limit}
        )
        hits = [
            SearchHit(doc_id=hit['title'], title=hit['title'], snippet=_plain(hit['snippet']))
            for hit in answer.get('query', {}).get('search', [])
        ]
        with self._cache_lock:
            self._searches[(query, limit)] = hits

        return hits

    def _fetch(self, doc_id: str) -> Document:
        with self._cache_lock:
            if doc_id in self._cache:
                return self._cache[doc_id]

        answer = self._call(
            {
                'action': 'query',
                'prop': 'extracts|info',
                'explaintext': 1,
                'inprop': 'url',
                'redirects': 1,
                'titles': doc_id,
            }
        )
        pages = list(answer.get('query', {}).get('pages', {}).values())
        if not pages or 'missing' in pages[0] or not pages[0].get('extract'):
            raise KeyError(doc_id)

        page = pages[0]
        document = Document(
            doc_id=page['title'], title=page['title'], url=page['fullurl'], text=page['extract']
        )
        with self._cache_lock:
            self._cache[doc_id] = document
            self._cache[document.doc_id] = document

        if self.save_to:
            self.save_to.mkdir(parents=True, exist_ok=True)
            (self.save_to / f'{_file_name(document.title)}.md').write_text(_to_markdown(document))

        return document

    def _call(self, parameters: dict) -> dict:
        """One call to Wikipedia. When it says to slow down (429) or is busy
        (503), wait as long as it asks, and try again, up to MAX_TRIES. Any
        other failure raises an OSError, like any network error."""
        query = urllib.parse.urlencode({**parameters, 'format': 'json', 'formatversion': 1})
        contact = os.environ.get('WIKIPEDIA_CONTACT', '').strip()
        agent = f'{USER_AGENT} ({contact})' if contact else USER_AGENT
        request = urllib.request.Request(f'{WIKIPEDIA_API}?{query}', headers={'User-Agent': agent})

        with self._one_at_a_time:
            for attempt in range(1, MAX_TRIES + 1):
                try:
                    with urllib.request.urlopen(request, timeout=self.timeout) as response:
                        return json.loads(response.read())
                except urllib.error.HTTPError as error:
                    if error.code not in (429, 503) or attempt == MAX_TRIES:
                        raise

                    wait = error.headers.get('Retry-After', '')
                    time.sleep(int(wait) if wait.isdigit() else 2**attempt)

        raise OSError('Wikipedia did not answer.')


def _best_sentence(text: str, wanted: set[str]) -> str:
    sentences = re.split(r'(?<=[.!?])\s+|\n+', text)
    best = max(sentences, key=lambda sentence: len(wanted & set(words_in(sentence))))
    return best.strip()[:300]


def _plain(html: str) -> str:
    """Wikipedia's search snippets mark the matching words with HTML."""
    return re.sub(r'<[^>]+>', '', html).replace('&quot;', '"').replace('&amp;', '&')


def _file_name(title: str) -> str:
    return re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')


def _to_markdown(document: Document) -> str:
    return (
        f'# {document.title}\n\nSource: {document.url}\nSaved: {datetime.now(UTC).date().isoformat()}\n\n'
        f'{document.text}\n'
    )


def _from_markdown(text: str) -> Document:
    lines = text.splitlines()
    title = lines[0].lstrip('# ').strip()
    url = next((line[len('Source: ') :] for line in lines if line.startswith('Source: ')), '')
    body = '\n'.join(line for line in lines[1:] if not line.startswith(('Source: ', 'Saved: ')))
    return Document(doc_id=title, title=title, url=url, text=body.strip())


# ---------- Tokens ----------


def count_tokens(text: str) -> int:
    """Roughly how many tokens a text is: about four characters each. Count
    the text you send, and the reply."""
    return max(1, len(text) // 4)


# Stop researching when less than this share of the budget is left, so the
# write-up always has enough.
WRAP_UP_SHARE = 0.25

# Real articles are long. Send the model at most this many characters from
# each one, so a few articles fit in a small model's context.
MAX_CHARS_PER_ARTICLE = 4_000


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
    """One thing the articles say, and the doc_ids of the articles that say it."""

    text: str
    sources: list[str] = Field(description='The doc_ids of the articles that support it')


class Findings(BaseModel):
    """What the articles say about one sub-question."""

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


def to_markdown(report: ResearchReport, library: Library | None = None) -> str:
    """The report as Markdown, with numbered sources at the end. Pass the
    library to give each source its web address."""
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

    lines += ['## Sources', '']
    for doc_id, number in numbers.items():
        url = library.url_of(doc_id) if library is not None else ''
        lines.append(f'{number}. {doc_id}' + (f' ({url})' if url else ''))

    return '\n'.join(lines)


# ---------- Saving articles for offline use ----------


def save_articles(titles: list[str], folder: Path = ARTICLES_FOLDER) -> None:
    """Read each article from Wikipedia, and save it in the folder."""
    library = Wikipedia(save_to=folder)
    for title in titles:
        try:
            document = library.read(title)
            print(f'Saved {document.title} ({len(document.text):,} characters)')
        except KeyError:
            print(f'Not found on Wikipedia: {title}')
        except OSError as error:
            print(f'Could not save {title}: {error}')


if __name__ == '__main__':
    from dotenv import load_dotenv

    load_dotenv()
    save_articles(sys.argv[1:])
