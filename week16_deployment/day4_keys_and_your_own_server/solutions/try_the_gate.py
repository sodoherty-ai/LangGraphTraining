"""Day 4, exercise 1: try the gate. Done for you.

Add PLAYER_KEYS to your .env first (see .env.example). With the server
running (see satchel.py), run it from this day's folder:
    uv run exercises/try_the_gate.py

Ada and Brin each pack their satchel. Then each looks for satchels, and
Brin tries to open Ada's.
"""

import os

from dotenv import load_dotenv
from langgraph_sdk import get_sync_client
from langgraph_sdk.errors import AuthenticationError, NotFoundError

SERVER_URL = 'http://127.0.0.1:2024'


def key_for(player: str) -> str:
    for pair in os.getenv('PLAYER_KEYS', '').split(','):
        name, _, key = pair.partition(':')
        if name.strip() == player:
            return key.strip()

    raise ValueError(f'Add a key for {player} to PLAYER_KEYS in your .env.')


def main() -> None:
    load_dotenv()
    ada = get_sync_client(url=SERVER_URL, headers={'x-player-key': key_for('ada')})
    brin = get_sync_client(url=SERVER_URL, headers={'x-player-key': key_for('brin')})

    satchel = ada.threads.create()
    ada.runs.wait(satchel['thread_id'], 'satchel', input={'item': 'silver key'})
    brin_satchel = brin.threads.create()
    brin.runs.wait(brin_satchel['thread_id'], 'satchel', input={'item': 'rope'})

    for player, client in [('Ada', ada), ('Brin', brin)]:
        owners = sorted({thread['metadata'].get('owner') for thread in client.threads.search()})
        print(f'{player} finds satchels belonging to: {owners}')

    try:
        items = brin.threads.get_state(satchel['thread_id'])['values']['items']
        print(f"Brin opens Ada's satchel, and finds: {items}. The gate is open!")
    except NotFoundError:
        print("Brin tries to open Ada's satchel: not found. The gate holds.")

    try:
        get_sync_client(url=SERVER_URL, headers={'x-player-key': 'let-me-in'}).threads.search()
        print('A stranger with a made-up key gets in. The gate is open!')
    except AuthenticationError:
        print('A stranger with a made-up key: turned away. The gate holds.')


if __name__ == '__main__':
    main()
