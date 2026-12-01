"""Week 16 capstone: the keys to Grafholt. (Done for you)

langgraph.json, at the top of the repo, names `auth` below, so the
server checks every request. It's day 4's gatekeeper, with one more
rule: players may read the day's quest from the store, and nothing else
there. The game's graphs use the store freely, as auth only checks
requests from clients.

The keys come from PLAYER_KEYS in your .env, as on day 4.
"""

import os

from langgraph_sdk import Auth

KEY_HEADER = b'x-player-key'
PUBLIC = ('quests',)  # the part of the store that players may read

auth = Auth()


def load_keys() -> dict[str, str]:
    """Each key in PLAYER_KEYS, and the player it belongs to."""
    keys = {}
    for pair in os.getenv('PLAYER_KEYS', '').split(','):
        if ':' in pair:
            player, key = pair.split(':', 1)
            keys[key.strip()] = player.strip()

    return keys


@auth.authenticate
async def who_is_it(headers: dict) -> str:
    """The player whose key is in the request's headers."""
    player = load_keys().get(headers.get(KEY_HEADER, b'').decode())
    if player is None:
        raise Auth.exceptions.HTTPException(status_code=401, detail='Unknown player key')

    return player


@auth.on.threads
async def own_threads(ctx: Auth.types.AuthContext, value: dict) -> dict:
    """Each player only finds their own saves."""
    owner = {'owner': ctx.user.identity}
    value.setdefault('metadata', {}).update(owner)
    return owner


@auth.on.store
async def public_store(ctx: Auth.types.AuthContext, value: dict) -> None:
    """Players may read the quests, and nothing else in the store. 403
    is the web's code for "I know who you are, and the answer is no"."""
    if tuple(value['namespace'])[: len(PUBLIC)] != PUBLIC:
        raise Auth.exceptions.HTTPException(status_code=403, detail='Only the quests are public')


@auth.on
async def everything_else(ctx: Auth.types.AuthContext, value: dict) -> bool:
    """Everything else, like assistants and crons: any player may use it."""
    return True
