"""Day 4, exercise 1: the gatekeeper.

Every player keeps their satchel on the server, and no one may peek in
anyone else's. Write the server's auth: who is asking, and which threads
they may see. langgraph.json, next to this file, names `auth` below.

Check your work, from this day's folder:
    uv run pytest -k ex1

Then start the server, from this day's folder:
    uv run --directory exercises langgraph dev --no-browser

and, in a second terminal, from this day's folder:
    uv run exercises/try_the_gate.py
"""

import os

from langgraph_sdk import Auth

KEY_HEADER = b'x-player-key'

auth = Auth()


def load_keys() -> dict[str, str]:
    """Done for you. Each key in PLAYER_KEYS, and the player it belongs to."""
    keys = {}
    for pair in os.getenv('PLAYER_KEYS', '').split(','):
        if ':' in pair:
            player, key = pair.split(':', 1)
            keys[key.strip()] = player.strip()

    return keys


@auth.authenticate
async def who_is_it(headers: dict) -> str:
    """Return the player whose key is in the request's headers.

    1. headers is a dict of bytes. Get the key with
       headers.get(KEY_HEADER, b'').decode()
    2. Look it up in load_keys(). If it isn't there, raise
       Auth.exceptions.HTTPException(status_code=401, detail='Unknown player key')
    3. Return the player's name."""

    key = headers.get(KEY_HEADER, b'').decode()
    player = load_keys().get(key)
    if player is None:
        raise Auth.exceptions.HTTPException(status_code=401, detail='Unknown player key')

    return player


@auth.on.threads
async def own_threads(ctx: Auth.types.AuthContext, value: dict) -> dict:
    """Keep each player to their own threads.

    1. The player is ctx.user.identity. Make owner = {'owner': player}.
    2. Label the thread: value.setdefault('metadata', {}) gives the
       request's metadata, making it if needed. Update it with owner.
    3. Return owner. The server uses it as a filter, so a player only
       finds threads whose metadata matches it."""

    owner = {'owner': ctx.user.identity}
    metadata = value.setdefault('metadata', {})
    metadata.update(owner)
    return owner


@auth.on
async def everything_else(ctx: Auth.types.AuthContext, value: dict) -> bool:
    """Done for you. Everything else, like assistants: any player may use it."""
    return True
