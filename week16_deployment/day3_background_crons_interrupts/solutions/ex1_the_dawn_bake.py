"""Day 3, exercise 1: the dawn bake.

The baker's oven is slow, so it bakes in the background while she serves
customers. Every morning at five, a cron bakes a dozen loaves before she
wakes. The loaves go on the shelf, in the server's store.

Check your work, from this day's folder:
    uv run pytest -k ex1

Then, with the server running in another terminal (see village.py):
    uv run exercises/ex1_the_dawn_bake.py
"""

import time

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'
DAWN = '0 5 * * *'  # five in the morning, every day, in UTC
DOZEN = 12


def bake_in_background(client: SyncLangGraphClient, loaves: int) -> int:
    """Bake in the background, serve meanwhile, and return how many loaves
    are on the shelf when the bake is done.

    1. Make a thread with client.threads.create().
    2. Start a background run on it: client.runs.create(thread_id, 'oven',
       input={'loaves': loaves}). It returns the run, with its 'run_id'.
    3. print('The oven is baking. Serving customers meanwhile...')
    4. Wait for it: client.runs.join(thread_id, run_id) returns the final
       state. Return its 'on_shelf'."""

    thread_id = client.threads.create()['thread_id']
    run = client.runs.create(thread_id, 'oven', input={'loaves': loaves})
    print('The oven is baking. Serving customers meanwhile...')
    return client.runs.join(thread_id, run['run_id'])['on_shelf']


def schedule_dawn_bake(client: SyncLangGraphClient) -> str:
    """Make sure the oven bakes a dozen loaves at dawn, and return the
    cron's 'cron_id'. The server keeps crons, so never make a second one.

    1. crons.search() needs the oven's assistant_id, not the graph's name.
       Find the oven's assistant with client.assistants.search(
       graph_id='oven', name='oven'), and take the first one's
       'assistant_id'.
    2. client.crons.search(assistant_id=assistant_id) lists its crons. If
       there are any, return the first one's 'cron_id'.
    3. If not, make one: client.crons.create('oven', schedule=DAWN,
       input={'loaves': DOZEN}), and return its 'cron_id'."""

    oven = client.assistants.search(graph_id='oven', name='oven')[0]
    crons = client.crons.search(assistant_id=oven['assistant_id'])
    if crons:
        return crons[0]['cron_id']

    return client.crons.create('oven', schedule=DAWN, input={'loaves': DOZEN})['cron_id']


def loaves_on_shelf(client: SyncLangGraphClient) -> int:
    """Return how many loaves are on the shelf, from the server's store.

    client.store.get_item(('bakery',), 'shelf') returns the item, or None
    if nothing has been baked yet. The item's 'value' is a dict, and its
    'loaves' is the count. Return 0 if there's no item."""

    shelf = client.store.get_item(('bakery',), 'shelf')
    if shelf is None:
        return 0

    return shelf['value']['loaves']


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    print(f'Loaves on the shelf: {loaves_on_shelf(client)}')

    start = time.perf_counter()
    on_shelf = bake_in_background(client, 4)
    print(f'Four loaves baked in {time.perf_counter() - start:.0f} seconds.')
    print(f'Loaves on the shelf: {on_shelf}')

    cron_id = schedule_dawn_bake(client)
    print(f'The dawn bake is set: {cron_id}')


if __name__ == '__main__':
    main()
