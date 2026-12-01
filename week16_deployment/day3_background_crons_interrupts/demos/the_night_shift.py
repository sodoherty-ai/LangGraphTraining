"""Day 3 demo: the night shift.

Start the server first, in its own terminal, from this day's folder:
    uv run --directory demos langgraph dev --no-browser

Then run this in a second terminal, from this day's folder:
    uv run demos/the_night_shift.py

The chronicler writes in the background while this program gets on with
other work. Then the bell is set to ring every minute, for five minutes.
Run it again in a minute or two to hear how often it has rung. The
numbered comments match the lesson.
"""

import time
from datetime import UTC, datetime, timedelta

from langgraph_sdk import get_sync_client

SERVER_URL = 'http://127.0.0.1:2024'
EVENTS = 'The bridge reopened. A goose stole three pies. The mill wheel turned again.'
EVERY_MINUTE = '* * * * *'
RING_FOR = timedelta(minutes=5)


def main() -> None:
    client = get_sync_client(url=SERVER_URL)

    # 3. A background run: create() returns at once, and the run carries on.
    #    It runs on a thread, so the run can be found again by the thread's id.
    thread_id = client.threads.create()['thread_id']
    run = client.runs.create(thread_id, 'chronicler', input={'events': EVENTS})
    print(f'The chronicler has started: {run["status"]}')

    # 4. Meanwhile, this program is free. Check on the run now and then.
    while client.runs.get(thread_id, run['run_id'])['status'] in ('pending', 'running'):
        print('  ...the quill scratches on')
        time.sleep(1)

    # 5. join() waits for a run to finish, and returns its final state.
    result = client.runs.join(thread_id, run['run_id'])
    print(f'\nThe chronicle:\n{result["entry"]}\n')

    # 6. A cron runs a graph on a schedule. The server keeps it, so look first.
    bell = client.assistants.search(graph_id='bell', name='bell')[0]
    if client.crons.search(assistant_id=bell['assistant_id']):
        print('The bell is already set to ring.')
    else:
        stop_at = datetime.now(UTC) + RING_FOR
        client.crons.create('bell', schedule=EVERY_MINUTE, input={}, end_time=stop_at)
        print('The bell will ring every minute, for five minutes.')

    # 7. A run leaves what it finds in the store, for any client to read.
    rings = client.store.get_item(('bell',), 'rings')
    if rings:
        print(f'It has rung {rings["value"]["count"]} times, last at {rings["value"]["last"]}.')
    else:
        print('It has not rung yet. Run this again in a minute.')


if __name__ == '__main__':
    main()
