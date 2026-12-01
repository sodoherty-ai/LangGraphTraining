"""Day 2, exercise 1: the guest book.

Every guest at the Prancing Goat gets their own thread on the server, so
the innkeeper knows how often they've come. Find a guest's thread by its
metadata, or make one the first time they visit.

Check your work, from this day's folder:
    uv run pytest -k ex1

Then, with the server running in another terminal (see inn.py):
    uv run exercises/ex1_the_guest_book.py
"""

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'
VISITS = [
    ('Ada', 'Good evening! A room for the night, please.'),
    ('Brin', 'One mug of cider, if you please.'),
    ('Ada', 'Hello again! Is my old room free?'),
]


def thread_for(client: SyncLangGraphClient, guest: str) -> str:
    """Return the thread_id of the guest's thread, making it if needed.

    1. Search for it: client.threads.search(metadata={'guest': guest})
       returns a list of threads. If it isn't empty, return the first
       one's 'thread_id'.
    2. If not, make one: client.threads.create(metadata={'guest': guest}),
       and return its 'thread_id'."""

    found = client.threads.search(metadata={'guest': guest})
    if found:
        return found[0]['thread_id']

    return client.threads.create(metadata={'guest': guest})['thread_id']


def visit(client: SyncLangGraphClient, guest: str, words: str) -> str:
    """The guest says words to the innkeeper. Run the 'innkeeper' graph
    with client.runs.wait() on the guest's thread, from thread_for(), with
    input={'words': words}, and return the result's 'reply'."""

    result = client.runs.wait(thread_for(client, guest), 'innkeeper', input={'words': words})
    return result['reply']


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    for guest, words in VISITS:
        print(f'{guest}: {words}')
        print('The innkeeper is thinking...')
        print(f'Innkeeper: {visit(client, guest, words)}\n')


if __name__ == '__main__':
    main()
