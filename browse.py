"""Read the course in your web browser.

Run it from the course folder (the one with START_HERE.md):

    uv run browse.py

It starts a small web server on your own computer and opens the course in your browser.
Press Ctrl+C in the terminal to stop it.
"""

import json
import re
import webbrowser
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

COURSE_FOLDER = Path(__file__).resolve().parent
PAGE_FILE = COURSE_FOLDER / 'browse.html'
HOST = '127.0.0.1'
PORT = 8090

# Files a browser should show as plain text instead of downloading.
TEXT_SUFFIXES = {'.py', '.md', '.toml', '.json', '.txt', '.yaml', '.yml', '.example'}


def first_heading(readme: Path) -> str:
    """Return the first '# ' heading in a README, or the folder name if there isn't one."""
    for line in readme.read_text(encoding='utf-8').splitlines():
        if line.startswith('# '):
            return line[2:].strip()

    return readme.parent.name


def page_entry(readme: Path) -> dict:
    """Describe one README for the sidebar: its title, its path, and its quiz if it has one."""
    quiz = readme.parent / 'quiz.html'

    return {
        'title': first_heading(readme),
        'path': readme.relative_to(COURSE_FOLDER).as_posix(),
        'quiz': quiz.relative_to(COURSE_FOLDER).as_posix() if quiz.exists() else None,
    }


def build_contents() -> list[dict]:
    """Scan the course folder and return the sidebar sections, in course order."""
    sections = []

    # The pages at the top of the course
    intro_pages = [
        COURSE_FOLDER / name
        for name in ('START_HERE.md', 'COURSE_PLAN.md')
        if (COURSE_FOLDER / name).exists()
    ]
    sections.append({'title': 'Start here', 'pages': [page_entry(page) for page in intro_pages]})

    # One section per week: the week's README, then each day in order
    for week_folder in sorted(COURSE_FOLDER.glob('week[0-9][0-9]_*')):
        week_readme = week_folder / 'README.md'
        day_readmes = sorted(week_folder.glob('day[0-9]*/README.md'))

        pages = [page_entry(week_readme)] if week_readme.exists() else []
        pages += [page_entry(day_readme) for day_readme in day_readmes]

        if pages:
            title = first_heading(week_readme) if week_readme.exists() else week_folder.name
            sections.append({'title': title, 'pages': pages})

    # The expert challenges: whatever READMEs exist right now
    challenges_folder = COURSE_FOLDER / 'expert_challenges'
    challenge_readmes = [challenges_folder / 'README.md']
    challenge_readmes += sorted(challenges_folder.glob('*/README.md'))
    challenge_pages = [page_entry(readme) for readme in challenge_readmes if readme.exists()]

    if challenge_pages:
        sections.append({'title': 'Expert challenges', 'pages': challenge_pages})

    return sections


class CourseHandler(SimpleHTTPRequestHandler):
    """Serves the browser page, the contents list, and files from the course folder."""

    def do_GET(self) -> None:
        url_path = self.path.split('?', 1)[0].split('#', 1)[0]

        if url_path in ('/', '/index.html'):
            self.send_bytes(PAGE_FILE.read_bytes(), 'text/html; charset=utf-8')
            return

        if url_path == '/contents.json':
            body = json.dumps(build_contents()).encode('utf-8')
            self.send_bytes(body, 'application/json')
            return

        # Never hand out hidden files or folders, such as .env (it holds your API keys)
        if any(part.startswith('.') for part in url_path.split('/')):
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        super().do_GET()

    def list_directory(self, path):
        """Don't show folder listings, only files."""
        self.send_error(HTTPStatus.NOT_FOUND)

    def guess_type(self, path) -> str:
        """Show code and Markdown as text in the browser instead of downloading it."""
        if Path(path).suffix in TEXT_SUFFIXES:
            return 'text/plain; charset=utf-8'

        return super().guess_type(path)

    def end_headers(self) -> None:
        # Always fetch the latest version, so edits show up when you reload
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def send_bytes(self, body: bytes, content_type: str) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args) -> None:
        """Keep the terminal quiet: only show requests that failed."""
        status = str(args[1]) if len(args) > 1 else ''

        if re.fullmatch(r'[45]\d\d', status):
            super().log_message(format, *args)


def main() -> None:
    handler = partial(CourseHandler, directory=str(COURSE_FOLDER))

    try:
        server = ThreadingHTTPServer((HOST, PORT), handler)
    except OSError:
        print(f'Port {PORT} is already in use. Is the course browser already running?')
        print(f'If so, open http://{HOST}:{PORT} in your browser.')
        return

    address = f'http://{HOST}:{PORT}'
    print(f'The course is open at {address}')
    print('Press Ctrl+C here to stop.')
    webbrowser.open(address)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
