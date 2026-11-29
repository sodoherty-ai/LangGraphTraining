"""Day 1, exercise 1: the guestbook.

The Lantern Inn keeps a guestbook. Anyone can sign it, and the innkeeper
can read it back, oldest entry first. No graph today: just the store.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from uuid import uuid4

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

GUESTBOOK = ('inn', 'guestbook')
MAX_ENTRIES = 100


def sign(store: BaseStore, guest: str, message: str) -> None:
    """Save one entry in the GUESTBOOK namespace.

    Every entry needs its own key, or each one would replace the last.
    Use str(uuid4()): uuid4() makes a new random id every time, and
    str() turns it into the string a key must be. The value is
    {'guest': guest, 'message': message}."""

    # TODO


def read_guestbook(store: BaseStore) -> list[str]:
    """Return every entry as 'guest: message', oldest first.

    search() returns at most 10 items unless you pass limit=, so pass
    limit=MAX_ENTRIES. It doesn't promise any order either, so sort the
    items by their .created_at before you build the strings."""

    # TODO
    return []


def tear_out(store: BaseStore, guest: str) -> int:
    """Delete every entry the guest wrote, and return how many there were.

    Search the GUESTBOOK (with limit=MAX_ENTRIES), and delete each item
    whose value's 'guest' is this guest, with store.delete(namespace, key)."""

    # TODO
    return 0


def main() -> None:
    store = InMemoryStore()
    sign(store, 'Ada', 'Lovely stew, and a warm fire.')
    sign(store, 'Bram', 'The bed squeaks.')
    sign(store, 'Ada', 'Back again. Still lovely.')
    print('\n'.join(read_guestbook(store)))
    print(f'\nBram tears out {tear_out(store, "Bram")} page.')
    print('\n'.join(read_guestbook(store)))


if __name__ == '__main__':
    main()
