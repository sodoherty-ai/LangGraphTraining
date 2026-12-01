"""Day 4 demo: who's asking? The server's auth.

langgraph.json names `auth` below, so the server runs it on every request.
The keys come from PLAYER_KEYS in your .env, never from the code. The
numbered comments match the lesson.
"""

import os

from langgraph_sdk import Auth

# 1. One Auth object for the server. Its decorators add the checks.
auth = Auth()


def load_keys() -> dict[str, str]:
    """Each key in PLAYER_KEYS, and the player it belongs to."""
    keys = {}
    for pair in os.getenv('PLAYER_KEYS', '').split(','):
        if ':' in pair:
            player, key = pair.split(':', 1)
            keys[key.strip()] = player.strip()

    return keys


# 2. Every request: read the key from its headers, and say who it is.
#    Headers arrive as bytes, so decode them. No key, or a wrong one, is
#    turned away with status 401, which means "who are you?".
@auth.authenticate
async def who_is_it(headers: dict) -> str:
    key = headers.get(b'x-player-key', b'').decode()
    player = load_keys().get(key)
    if player is None:
        raise Auth.exceptions.HTTPException(status_code=401, detail='Unknown player key')

    return player


# 3. Every request about threads: label a new thread with its owner, and
#    return a filter, so a player only ever finds their own.
@auth.on.threads
async def own_threads(ctx: Auth.types.AuthContext, value: dict) -> dict:
    owner = {'owner': ctx.user.identity}
    metadata = value.setdefault('metadata', {})
    metadata.update(owner)
    return owner


# 4. Everything else: assistants, crons and the store. The server warns
#    about any part with no handler, so say plainly that players may use them.
@auth.on
async def everything_else(ctx: Auth.types.AuthContext, value: dict) -> bool:
    return True
