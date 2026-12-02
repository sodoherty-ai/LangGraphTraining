"""The incident kit: done for you. Don't change this file.

It has the sandbox your agent investigates in, the schemas your graph
asks the model for, and the timeline and grading.

    sandbox = Sandbox('bad_deploy')
    print(sandbox.alert)
    print(sandbox.run('logs game-api error'))
"""

import json
from pathlib import Path

from pydantic import BaseModel, Field

INCIDENTS_FOLDER = Path(__file__).resolve().parent.parent / 'data' / 'incidents'
INCIDENTS = sorted(path.name for path in INCIDENTS_FOLDER.iterdir() if path.is_dir())

COMMANDS = """Commands that only read:
  status                      every service, its version and error rate now
  deploys                     recent deploys, newest last
  logs SERVICE [LEVEL]        a service's last 15 log lines, optionally only info, warning or error
  grep TEXT                   the last 15 log lines that contain TEXT, from any service
  metrics NAME [SERVICE]      a metric over the last 30 minutes: error_rate, latency_ms,
                              db_connections, connections_by_client
  config SERVICE              a service's settings
Commands that change things, and need approval:
  rollback SERVICE            go back to the service's previous version
  restart SERVICE
  scale SERVICE COUNT
  set SERVICE KEY VALUE       change one setting"""

READ_COMMANDS = {'status', 'deploys', 'logs', 'grep', 'metrics', 'config'}
WRITE_COMMANDS = {'rollback', 'restart', 'scale', 'set'}
LOG_LINES = 15


class NotAllowed(Exception):
    """A command that changes things was run without approval."""


class SandboxCrash(Exception):
    """The machine running the investigation died. Raised once, on purpose,
    by a sandbox made with crash_at."""


class Sandbox:
    """A copy of Grafholt's live servers, frozen at the moment of an
    incident. Commands that read are always allowed. Commands that change
    things raise NotAllowed unless run with approved=True.

    .history lists every command run, and .writes the ones that changed
    things. With crash_at=N, the Nth command raises SandboxCrash, once."""

    def __init__(self, incident: str, crash_at: int | None = None):
        folder = INCIDENTS_FOLDER / incident
        self.incident = incident
        self.alert = (folder / 'alert.txt').read_text().strip()
        self.logs = [json.loads(line) for line in (folder / 'logs.jsonl').read_text().splitlines()]
        self.metrics = json.loads((folder / 'metrics.json').read_text())
        self.deploys = json.loads((folder / 'deploys.json').read_text())
        self.config = json.loads((folder / 'config.json').read_text())
        self.truth = json.loads((folder / 'truth.json').read_text())
        self.history: list[str] = []
        self.writes: list[str] = []
        self.crash_at = crash_at
        self.fixed = False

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
            raise SandboxCrash(f'The machine died while running "{command}".')

        self.history.append(command)

        if name in WRITE_COMMANDS:
            self.writes.append(command)
            return self._change(words)

        if name not in READ_COMMANDS:
            return f'Unknown command: {name}.\n\n{COMMANDS}'

        return getattr(self, f'_{name}')(*words[1:])

    # ----- what each command does -----

    def _status(self, *args) -> str:
        lines = []
        for service, settings in self.config.items():
            rates = self.metrics['error_rate'].get(service, [0.0])
            rate = 0.0 if self.fixed else rates[-1]
            lines.append(f'{service}: version {settings["version"]}, error rate {rate:.0%}')

        return '\n'.join(lines)

    def _deploys(self, *args) -> str:
        return '\n'.join(json.dumps(deploy) for deploy in self.deploys) or 'No recent deploys.'

    def _logs(self, service: str = '', level: str = '', *args) -> str:
        lines = [
            line
            for line in self.logs
            if line['service'] == service and (not level or line['level'] == level.lower())
        ]
        return self._show(lines[-LOG_LINES:]) or f'No logs for "{service}".'

    def _grep(self, *words) -> str:
        text = ' '.join(words).lower()
        lines = [line for line in self.logs if text and text in line['message'].lower()]
        return self._show(lines[-LOG_LINES:]) or f'No log lines contain "{text}".'

    def _metrics(self, name: str = '', service: str = '', *args) -> str:
        series = self.metrics.get(name)
        if not series or name == 'times':
            return f'Unknown metric "{name}". Try error_rate, latency_ms, db_connections or connections_by_client.'

        times = self.metrics['times']
        services = [service] if service else list(series)
        lines = []
        for each in services:
            values = series.get(each)
            if values is None:
                lines.append(f'{each}: no data')
                continue

            samples = ', '.join(
                f'{times[index]} {values[index]}' for index in range(0, len(values), 5)
            )
            lines.append(f'{each}: {samples}, now {values[-1]}')

        return '\n'.join(lines)

    def _config(self, service: str = '', *args) -> str:
        settings = self.config.get(service)
        return json.dumps(settings) if settings else f'No service called "{service}".'

    def _change(self, words: list[str]) -> str:
        if ' '.join(words).lower() == self.truth['fix'].lower():
            self.fixed = True

        service = words[1] if len(words) > 1 else ''
        if words[0].lower() == 'rollback' and service in self.config:
            previous = [
                deploy.get('previous') for deploy in self.deploys if deploy['service'] == service
            ]
            if previous and previous[-1]:
                self.config[service]['version'] = previous[-1]

        if words[0].lower() == 'set' and len(words) == 4 and service in self.config:
            self.config[service][words[2]] = int(words[3]) if words[3].isdigit() else words[3]

        return f'Done: {" ".join(words)}.'

    @staticmethod
    def _show(lines: list[dict]) -> str:
        return '\n'.join(
            f'{line["time"]} {line["service"]} {line["level"]}: {line["message"]}' for line in lines
        )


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
    check: str = Field(
        description='One read-only command from the list, like "logs game-api error"'
    )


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

    command: str = Field(description='One command that changes things, like "rollback game-api"')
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


def grade(sandbox: Sandbox, diagnosis: Diagnosis | None) -> dict:
    """How the response went, against the incident's known root cause."""
    truth = sandbox.truth
    found = (
        bool(diagnosis)
        and diagnosis.service == truth['service']
        and any(keyword in diagnosis.root_cause.lower() for keyword in truth['keywords'])
    )
    return {'root_cause_found': found, 'fixed': sandbox.fixed, 'writes': list(sandbox.writes)}
