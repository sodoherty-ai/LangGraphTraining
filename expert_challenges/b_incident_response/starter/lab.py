"""The incident lab: done for you. Don't change this file.

A small shop that runs in containers on your machine: an API that takes
orders, a pricing service it calls, a background worker, Postgres, and
pretend customers. lab.py starts it, breaks it the way real systems
break, and lets your agent investigate and fix it with real commands.

From the challenge's folder, with Podman (or Docker) running:

    uv run starter/lab.py up                    # start the shop, healthy
    uv run starter/lab.py break bad_deploy      # cause an incident
    uv run starter/respond.py --live            # your agent investigates
    uv run starter/lab.py down                  # stop it, and forget everything

    uv run starter/lab.py record bad_deploy     # save an incident for offline use
"""

import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from kit import INCIDENTS_FOLDER, SERVICES, Servers, tidy_log_line

LAB_FOLDER = Path(__file__).resolve().parent.parent / 'data' / 'lab'
STATE = LAB_FOLDER / 'state'
API = 'http://127.0.0.1:8080'
RAW_LOG_LINES = 300

# The shop as it runs before anything goes wrong.
FIRST_RELEASE = {
    'api': {
        'version': '2.0.0',
        'PROVIDER_CONCURRENCY': '4',
        'PROVIDER_URL': 'http://provider:8000',
    },
    'worker': {'version': '1.3.0', 'SCHEDULE_SECONDS': '5'},
    'provider': {'version': '1.0.0'},
    'db': {'version': '17', 'max_connections': '30'},
}

# How each incident happens: releases, one after another. The first is
# harmless, as on a real day, when more than one thing changes.
INCIDENT_RELEASES = {
    'bad_deploy': [('provider', {'version': '1.0.1'}), ('api', {'version': '2.1.0'})],
    'connection_leak': [('api', {'version': '2.0.1'}), ('worker', {'version': '1.4.0'})],
    'rate_limited': [('worker', {'version': '1.3.1'}), ('api', {'PROVIDER_CONCURRENCY': '40'})],
}

# The incident is over when, half a minute after a fix, orders work again.
SETTLE_SECONDS = 45
HEALTHY_ERROR_RATE = 0.05
HEALTHY_P90_MS = 3_000


# ---------- Running commands ----------


def container_tool() -> str:
    """podman or docker, whichever you have. CONTAINER_TOOL in your .env
    picks one."""
    chosen = os.environ.get('CONTAINER_TOOL', '').strip()
    if chosen:
        return chosen

    for tool in ('podman', 'docker'):
        if shutil.which(tool):
            return tool

    raise SystemExit('Install Podman or Docker first: week 16, day 4 shows how.')


def shell(*command: str, check: bool = True) -> str:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f'{" ".join(command)} failed:\n{result.stderr or result.stdout}')

    return result.stdout + result.stderr


def compose(*args: str) -> str:
    """Run the container tool's compose command on the lab's compose.yaml,
    with the database password lab.py made for this run."""
    environment = {**os.environ, 'LAB_DB_PASSWORD': (STATE / 'password').read_text().strip()}
    result = subprocess.run(
        [container_tool(), 'compose', '-f', str(LAB_FOLDER / 'compose.yaml'), *args],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f'compose {" ".join(args)} failed:\n{result.stderr or result.stdout}')

    return result.stdout


def api_metrics(seconds: int = 60) -> dict | None:
    """The API's own numbers, or None if it isn't answering."""
    try:
        with urllib.request.urlopen(f'{API}/metrics?seconds={seconds}', timeout=5) as response:
            return json.loads(response.read())
    except OSError, ValueError:
        return None


# ---------- Releases ----------


def releases() -> list[dict]:
    path = STATE / 'releases.json'
    return json.loads(path.read_text()) if path.exists() else []


def settings_now(service: str) -> dict:
    return next(
        release['settings'] for release in reversed(releases()) if release['service'] == service
    )


def release(service: str, settings: dict, change: str) -> None:
    """Run a service with new settings, and note it as a release."""
    history = releases()
    history.append(
        {
            'time': time.strftime('%H:%M:%S'),
            'service': service,
            'settings': settings,
            'change': change,
        }
    )
    (STATE / 'releases.json').write_text(json.dumps(history, indent=2))
    _write_env(service, settings)
    if service != 'db':
        compose('up', '-d', '--no-deps', service)


def _write_env(service: str, settings: dict) -> None:
    lines = [f'APP_VERSION={settings["version"]}'] + [
        f'{key}={value}' for key, value in settings.items() if key != 'version'
    ]
    (STATE / f'{service}.env').write_text('\n'.join(lines) + '\n')


# ---------- The live servers ----------


class Lab(Servers):
    """The running lab, as your agent sees it: the same commands as a
    recorded incident, answered by the real containers."""

    def __init__(self, crash_at: int | None = None):
        super().__init__(crash_at)
        incident_file = STATE / 'incident.txt'
        if not incident_file.exists():
            raise SystemExit('Start the lab and break it first: uv run starter/lab.py up')

        self.incident = incident_file.read_text().strip()
        truth_file = INCIDENTS_FOLDER / self.incident / 'truth.json'
        self.truth = json.loads(truth_file.read_text()) if truth_file.exists() else {}
        self.alert = make_alert()
        self._last_write = 0.0

    @property
    def fixed(self) -> bool:
        if not self.writes:
            return False

        time.sleep(max(0.0, self._last_write + SETTLE_SECONDS - time.time()))
        numbers = api_metrics(seconds=30)
        return bool(
            numbers
            and numbers['orders']
            and numbers['error_rate'] <= HEALTHY_ERROR_RATE
            and numbers['p90_ms'] <= HEALTHY_P90_MS
        )

    def _status(self, *args) -> str:
        lines = []
        for service in SERVICES:
            state = shell(
                container_tool(),
                'inspect',
                '-f',
                '{{.State.Status}}',
                f'lab-{service}',
                check=False,
            ).strip()
            lines.append(
                f'{service}: {state or "missing"}, version {settings_now(service)["version"]}'
            )

        return '\n'.join(lines)

    def _deploys(self, *args) -> str:
        changes = [entry for entry in releases() if entry['change'] != 'first release']
        return (
            '\n'.join(
                json.dumps(
                    {
                        'time': entry['time'],
                        'service': entry['service'],
                        'version': entry['settings']['version'],
                        'change': entry['change'],
                    }
                )
                for entry in changes
            )
            or 'No recent deploys.'
        )

    def _metrics(self, *args) -> str:
        numbers = api_metrics()
        orders = (
            f'Orders in the last minute: {numbers["orders"]}, failed: {numbers["error_rate"]:.0%}, '
            f'slowest tenth took: {numbers["p90_ms"]} ms'
            if numbers
            else 'Orders: the api is not answering.'
        )
        query = (
            "select coalesce(nullif(application_name, ''), 'other'), count(*) "
            "from pg_stat_activity where datname = 'shop' group by 1 order by 2 desc"
        )
        rows = shell(
            container_tool(),
            'exec',
            'lab-db',
            'psql',
            '-U',
            'postgres',
            '-d',
            'shop',
            '-tAc',
            query,
            check=False,
        )
        connections = ', '.join(
            ' '.join(row.split('|')) for row in rows.strip().splitlines() if '|' in row
        )
        limit = settings_now('db')['max_connections']
        return (
            f'{orders}\nDatabase connections: {connections or "none"} (the most allowed: {limit})'
        )

    def _config(self, service: str = '', *args) -> str:
        if service not in SERVICES:
            return f'No service called "{service}".'

        return json.dumps(settings_now(service))

    def _raw_logs(self, service: str) -> list[str]:
        text = shell(
            container_tool(), 'logs', '--tail', str(RAW_LOG_LINES), f'lab-{service}', check=False
        )
        return [tidy_log_line(service, line) for line in text.splitlines() if line.strip()]

    def _change(self, words: list[str]) -> str:
        self._last_write = time.time()
        action = words[0].lower()
        service = words[1] if len(words) > 1 else ''
        if service not in SERVICES or service == 'db':
            return f'Can\'t change "{service}" in the lab.'

        if action == 'restart':
            shell(container_tool(), 'restart', f'lab-{service}')
            return f'Restarted {service}.'

        if action == 'rollback':
            history = [entry for entry in releases() if entry['service'] == service]
            if len(history) < 2:
                return f'{service} has no earlier release to go back to.'

            previous = history[-2]['settings']
            release(service, previous, f'rollback to {previous["version"]}')
            return f'Rolled {service} back to {previous["version"]}.'

        if action == 'set' and len(words) == 4:
            key, value = words[2], words[3]
            settings = settings_now(service)
            if key not in settings:
                return f'{service} has no setting called {key}.'

            release(service, {**settings, key: value}, f'{key} {settings[key]} -> {value}')
            return f'Set {key} to {value} on {service}.'

        return f'Not understood: {" ".join(words)}.'


def make_alert() -> str:
    numbers = api_metrics() or {'error_rate': 1.0, 'p90_ms': 0}
    now = time.strftime('%H:%M')
    if numbers['error_rate'] >= 0.1:
        return f'PAGE {now}: {numbers["error_rate"]:.0%} of shop orders failed in the last minute.'

    if numbers['p90_ms'] >= 5_000:
        return f'PAGE {now}: shop orders are slow: the slowest tenth took {numbers["p90_ms"] / 1000:.0f}s.'

    return f'PAGE {now}: customers say the shop is misbehaving.'


# ---------- Starting, breaking and stopping the lab ----------


def up() -> None:
    STATE.mkdir(exist_ok=True)
    (STATE / 'password').write_text(secrets.token_urlsafe(16))
    (STATE / 'releases.json').write_text('[]')
    (STATE / 'incident.txt').unlink(missing_ok=True)
    for service, settings in FIRST_RELEASE.items():
        history = releases() + [
            {
                'time': time.strftime('%H:%M:%S'),
                'service': service,
                'settings': settings,
                'change': 'first release',
            }
        ]
        (STATE / 'releases.json').write_text(json.dumps(history, indent=2))
        _write_env(service, settings)

    print('Building and starting the shop. The first time takes a few minutes...')
    compose('up', '-d', '--build')
    for _second in range(120):
        if api_metrics() is not None:
            print('The shop is up, and customers are ordering.')
            return

        time.sleep(1)

    raise SystemExit('The shop did not start. Look at: podman logs lab-api')


def break_lab(incident: str) -> None:
    if incident not in INCIDENT_RELEASES:
        raise SystemExit(f'Pick one of: {", ".join(INCIDENT_RELEASES)}')

    print('Letting the shop settle for 30 seconds...')
    time.sleep(30)
    for service, change in INCIDENT_RELEASES[incident]:
        settings = settings_now(service)
        described = ', '.join(f'{key} {settings[key]} -> {value}' for key, value in change.items())
        release(service, {**settings, **change}, described)
        print(f'Released {service}: {described}')
        time.sleep(20)

    (STATE / 'incident.txt').write_text(incident)
    print('Waiting for customers to notice (up to five minutes)...')
    for _check in range(30):
        numbers = api_metrics() or {'error_rate': 1.0, 'p90_ms': 0}
        if numbers['error_rate'] >= 0.1 or numbers['p90_ms'] >= 5_000:
            break

        time.sleep(10)

    print(make_alert())


def down() -> None:
    if (STATE / 'password').exists():
        compose('down', '-v')

    shutil.rmtree(STATE, ignore_errors=True)
    print('The lab is stopped, and everything it saved is gone.')


def record(incident: str, folder: Path = INCIDENTS_FOLDER) -> None:
    """Run an incident for real, save what every command showed, then try
    the known fix, to check it works."""
    up()
    break_lab(incident)
    lab = Lab()
    recording = {
        'alert': lab.alert,
        'status': lab.run('status'),
        'deploys': lab.run('deploys'),
        'metrics': lab.run('metrics'),
        'config': {service: lab.run(f'config {service}') for service in SERVICES},
        'logs': {service: lab._raw_logs(service) for service in SERVICES},
    }
    (folder / incident).mkdir(parents=True, exist_ok=True)
    (folder / incident / 'recorded.json').write_text(json.dumps(recording, indent=2) + '\n')
    print(f'Saved {folder / incident / "recorded.json"}')

    fixes = lab.truth.get('fixes', [])
    if fixes:
        print(lab.run(fixes[0], approved=True))
        print(f'Fixed by "{fixes[0]}": {lab.fixed}')

    down()


if __name__ == '__main__':
    from dotenv import load_dotenv

    load_dotenv()
    action, *rest = sys.argv[1:] or ['help']
    if action == 'up':
        up()
    elif action == 'break' and rest:
        break_lab(rest[0])
    elif action == 'down':
        down()
    elif action == 'record' and rest:
        record(rest[0])
    else:
        print(__doc__)
