"""Day 4 demo: two players, one server.

Add PLAYER_KEYS to your .env first (see .env.example). Then start the
server, in its own terminal, from this day's folder:
    uv run --directory demos langgraph dev --no-browser

Then run this in a second terminal, from this day's folder:
    uv run demos/the_two_players.py

The numbered comments match the lesson.
"""

import os

from dotenv import load_dotenv
from langgraph_sdk import get_sync_client
from langgraph_sdk.errors import AuthenticationError, NotFoundError

SERVER_URL = 'http://127.0.0.1:2024'


def key_for(player: str) -> str:
    """The player's key, from PLAYER_KEYS in .env. A real player would
    type theirs in, or their app would keep it."""
    for pair in os.getenv('PLAYER_KEYS', '').split(','):
        name, _, key = pair.partition(':')
        if name.strip() == player:
            return key.strip()

    raise ValueError(f'Add a key for {player} to PLAYER_KEYS in your .env.')


def main() -> None:
    load_dotenv()

    # 5. Each client sends its player's key in a header, with every request.
    ada = get_sync_client(url=SERVER_URL, headers={'x-player-key': key_for('ada')})
    brin = get_sync_client(url=SERVER_URL, headers={'x-player-key': key_for('brin')})

    thread = ada.threads.create()
    ada.runs.wait(thread['thread_id'], 'diary', input={'entry': 'Found a silver key.'})
    print(f'Ada wrote in her diary. Its owner: {thread["metadata"]["owner"]}')

    # 6. The filter: Brin only finds his own threads, and can't open Ada's.
    print(f'Threads Ada can find: {len(ada.threads.search())}')
    print(f'Threads Brin can find: {len(brin.threads.search())}')
    try:
        brin.threads.get_state(thread['thread_id'])
    except NotFoundError:
        print("Brin tries to read Ada's diary: not found")

    # 7. No key, no entry.
    stranger = get_sync_client(url=SERVER_URL, headers={'x-player-key': 'let-me-in'})
    try:
        stranger.threads.search()
    except AuthenticationError:
        print('A stranger with a made-up key: turned away')


if __name__ == '__main__':
    main()
