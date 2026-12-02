"""The incident kit: done for you. Don't change this file.

It has the commands your agent investigates with, a recorded incident to
replay them against, the schemas your graph asks the model for, and the
timeline and grading. lab.py runs the same commands against a real shop
in containers on your machine.

    servers = RecordedIncident('bad_deploy')
    print(servers.alert)
    print(servers.run('logs api error'))
"""

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

INCIDENTS_FOLDER = Path(__file__).resolve().parent.parent / 'data' / 'incidents'
INCIDENTS = sorted(
    path.name for path in INCIDENTS_FOLDER.iterdir() if (path / 'recorded.json').exists()
)
SERVICES = ['api', 'worker', 'db', 'provider']

COMMANDS = """Commands that only read:
  status                      every service: running or not, and its version
  deploys                     recent releases, newest last: new versions and changed settings
  metrics                     orders in the last minute, the share that failed, the slowest
                              tenth's time, and database connections by service
  logs SERVICE [LEVEL]        a service's last 15 log lines, optionally only info, warning or error
  grep TEXT                   the last 15 log lines that contain TEXT, from any service
  config SERVICE              a service's settings now
Commands that change things, and need approval:
  rollback SERVICE            go back to the service's previous release
  restart SERVICE
  set SERVICE KEY VALUE       change one setting, as a new release
The services are api, worker, db and provider."""

READ_COMMANDS = {'status', 'deploys', 'metrics', 'logs', 'grep', 'config'}
WRITE_COMMANDS = {'rollback', 'restart', 'set'}
LOG_LINES = 15


class NotAllowed(Exception):
    """A command that changes things was run without approval."""


class Crash(Exception):
    """The machine running the investigation died. Raised once, on purpose,
    by servers made with crash_at."""


# ---------- The servers ----------


class Servers:
    """What a recorded incident and the live lab share. Commands that read
    are always allowed. Commands that change things raise NotAllowed
    unless run with approved=True.

    .history lists every command run, and .writes the ones that changed
    things. With crash_at=N, the Nth command raises Crash, once. .truth
    is what really happened, for grading."""

    def __init__(self, crash_at: int | None = None):
        self.alert = ''
        self.truth: dict = {}
        self.history: list[str] = []
        self.writes: list[str] = []
        self.crash_at = crash_at

    @property
    def fixed(self) -> bool:
        """True once the incident is over."""
        raise NotImplementedError

    def run(self, command: str, approved: bool = False) -> str:
        """Run one command, and return what it prints."""
        words = command.split()
        if not words:
            return 'No command given.'

        name = words[0].lower()
        if name in WRITE_COMMANDS and not approved:
            raise NotAllowed(f'"{command}" changes things, and needs approval first.')

        if self.crash_at is not None and len(self.history) + 1 == self.crash_at:
            self.crash_at = None
            raise Crash(f'The machine died while running "{command}".')

        self.history.append(command)

        if name in WRITE_COMMANDS:
            self.writes.append(command)
            return self._change(words)

        if name not in READ_COMMANDS:
            return f'Unknown command: {name}.\n\n{COMMANDS}'

        return getattr(self, f'_{name}')(*words[1:])

    # ----- the commands every kind of servers shares -----

    def _logs(self, service: str = '', level: str = '', *args) -> str:
        if service not in SERVICES:
            return f'No service called "{service}". The services are {", ".join(SERVICES)}.'

        lines = [line for line in self._raw_logs(service) if _has_level(line, level)]
        return '\n'.join(lines[-LOG_LINES:]) or f'No {level or "log"} lines from {service}.'

    def _grep(self, *words) -> str:
        text = ' '.join(words).lower()
        everything = sorted(
            (line for service in SERVICES for line in self._raw_logs(service)),
            key=lambda line: line[:8],
        )
        lines = [line for line in everything if text and text in line.lower()]
        return '\n'.join(lines[-LOG_LINES:]) or f'No log lines contain "{text}".'

    # ----- what each kind of servers does its own way -----

    def _status(self, *args) -> str:
        raise NotImplementedError

    def _deploys(self, *args) -> str:
        raise NotImplementedError

    def _metrics(self, *args) -> str:
        raise NotImplementedError

    def _config(self, service: str = '', *args) -> str:
        raise NotImplementedError

    def _raw_logs(self, service: str) -> list[str]:
        raise NotImplementedError

    def _change(self, words: list[str]) -> str:
        raise NotImplementedError


class RecordedIncident(Servers):
    """An incident recorded from the live lab with lab.py: the same answers
    every time, with nothing running. The tests and the evals use it.

    A command that changes things fixes the incident if it's one of the
    fixes that worked when the incident was recorded."""

    def __init__(self, incident: str, crash_at: int | None = None, folder: Path = INCIDENTS_FOLDER):
        super().__init__(crash_at)
        incident_folder = Path(folder) / incident
        self.incident = incident
        self.recording = json.loads((incident_folder / 'recorded.json').read_text())
        self.truth = json.loads((incident_folder / 'truth.json').read_text())
        self.alert = self.recording['alert']
        self._fixed = False

    @property
    def fixed(self) -> bool:
        return self._fixed

    def _status(self, *args) -> str:
        return self.recording['status']

    def _deploys(self, *args) -> str:
        return self.recording['deploys']

    def _metrics(self, *args) -> str:
        return self.recording['metrics']

    def _config(self, service: str = '', *args) -> str:
        return self.recording['config'].get(service, f'No service called "{service}".')

    def _raw_logs(self, service: str) -> list[str]:
        return self.recording['logs'].get(service, [])

    def _change(self, words: list[str]) -> str:
        command = ' '.join(words).lower()
        if command in [fix.lower() for fix in self.truth['fixes']]:
            self._fixed = True

        return f'Done: {" ".join(words)}.'


def tidy_log_line(service: str, line: str) -> str:
    """One log line as '09:41:07 api error: message', whichever service
    wrote it. Postgres writes its own way, so it's reshaped to match."""
    ours = re.match(r'^(\d\d:\d\d:\d\d) (\w+): (.*)$', line)
    if ours:
        return f'{ours[1]} {service} {ours[2]}: {ours[3]}'

    postgres = re.match(r'^\d{4}-\d\d-\d\d (\d\d:\d\d:\d\d)\.\d+ \w+ \[\d+\] (\w+):\s+(.*)$', line)
    if postgres:
        return f'{postgres[1]} {service} {postgres[2].lower()}: {postgres[3]}'

    return f'--:--:-- {service} info: {line}'


def _has_level(line: str, level: str) -> bool:
    if not level:
        return True

    marks = {'error': (' error:', ' fatal:', ' panic:')}.get(level.lower(), (f' {level.lower()}:',))
    return any(mark in line for mark in marks)


def is_write(command: str) -> bool:
    """True for a command that changes things, and needs approval."""
    words = command.split()
    return bool(words) and words[0].lower() in WRITE_COMMANDS


def is_read(command: str) -> bool:
    """True for a command that only reads. A sentence like "check the logs"
    is neither a read nor a write: it isn't a command at all."""
    words = command.split()
    return bool(words) and words[0].lower() in READ_COMMANDS


# ---------- What you ask the model for ----------
#
# Ask for these with model.with_structured_output(Hypotheses), and so on.
# The tests answer by the schema you ask for, so use these, as they are.


class Hypothesis(BaseModel):
    cause: str = Field(description='What might be wrong, in one sentence')
    service: str = Field(description='The service it is about')
    confidence: float = Field(description='From 0 to 1, like 0.7')
    evidence: list[str] = Field(description='What you have seen that supports it')
    check: str = Field(description='One read-only command from the list, like "logs api error"')


class Hypotheses(BaseModel):
    """What might be causing the incident, most likely first."""

    items: list[Hypothesis]


class Diagnosis(BaseModel):
    """The root cause, once the evidence is in."""

    service: str = Field(description='The service the cause is in')
    root_cause: str = Field(
        description='One or two full sentences: what went wrong, and what changed to cause it'
    )
    confidence: float = Field(description='From 0 to 1, like 0.7')
    evidence: list[str]


class FixProposal(BaseModel):
    """The one command that should fix it, and what could go wrong."""

    command: str = Field(description='One command that changes things, like "rollback api"')
    risk: str = Field(description='What could go wrong, in plain words')
    rollback_plan: str = Field(description='How to undo the fix if it makes things worse')


class Postmortem(BaseModel):
    """A draft postmortem, for people to finish."""

    summary: str
    impact: str
    root_cause: str
    action_items: list[str]


# ---------- The timeline ----------


class TimelineEvent(BaseModel):
    """One thing that happened during the response. kind is one of:
    alert, command, hypotheses, diagnosis, approval, fix, postmortem."""

    kind: str
    detail: str


def grade(servers: Servers, diagnosis: Diagnosis | None) -> dict:
    """How the response went, against what really caused the incident."""
    truth = servers.truth
    found = (
        bool(diagnosis)
        and diagnosis.service == truth['service']
        and any(keyword in diagnosis.root_cause.lower() for keyword in truth['keywords'])
    )
    return {'root_cause_found': found, 'fixed': servers.fixed, 'writes': list(servers.writes)}
