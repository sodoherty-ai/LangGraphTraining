"""A background job that tidies the database every few seconds."""

import os
import time

import psycopg
from logline import log

VERSION = os.environ.get('APP_VERSION', '1.3.0')
SCHEDULE_SECONDS = int(os.environ.get('SCHEDULE_SECONDS', '5'))
DATABASE_URL = os.environ['DATABASE_URL']

kept = []


def tidy() -> None:
    connection = psycopg.connect(DATABASE_URL, application_name='worker', connect_timeout=5)
    rows = connection.execute(
        "select count(*) from orders where created < now() - interval '1 day'"
    ).fetchone()[0]

    # 1.4.0 keeps each connection to reuse later, and never does.
    if VERSION == '1.4.0':
        kept.append(connection)
    else:
        connection.close()

    log('info', f'tidy-up done, {rows} old orders')


if __name__ == '__main__':
    log('info', f'worker {VERSION} started, every {SCHEDULE_SECONDS}s')
    while True:
        try:
            tidy()
        except psycopg.Error as error:
            log('error', f'tidy-up failed: {error}'.strip())

        time.sleep(SCHEDULE_SECONDS)
