"""Day 4, exercise 2: the treasure hunt.

A treasure hunter digs at each place on a map, one after another, and
hands every find to the town vault, which counts it as theirs. The
shovel sometimes breaks. When the hunt carries on, the places already
dug must not be dug again, and no find may go to the vault twice. The
hunter also keeps a running count of finds, across every hunt on the
same thread. Write the entrypoint.

    hunt(places): dig each place in turn -> claim each find -> today's finds, and the total

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it:
    uv run exercises/ex2_the_treasure_hunt.py
"""

from dataclasses import dataclass, field

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task

TREASURE = {'old well': 'a silver ring', 'crypt': 'a golden goblet', 'bridge': 'a lost boot'}
MAP = ['old well', 'hedge maze', 'crypt']


class ShovelBroke(Exception):
    """The shovel broke, and the run stopped."""


@dataclass
class Shovel:
    """Done for you. It breaks once, at the place named, and every dig is logged."""

    breaks_at: str = ''
    dug: list[str] = field(default_factory=list)


@dataclass
class Vault:
    """Done for you. The town vault, outside the workflow."""

    finds: list[str] = field(default_factory=list)


shovel = Shovel()
vault = Vault()


@task
def dig(place: str) -> str:
    """Done for you. Dig at one place. Returns the treasure, or '' if there's none."""
    shovel.dug.append(place)
    if place == shovel.breaks_at:
        shovel.breaks_at = ''
        print(f'  The shovel breaks at the {place}!')
        raise ShovelBroke(f'the shovel broke at the {place}')

    treasure = TREASURE.get(place, '')
    print(f'  Dug at the {place}: {treasure or "nothing"}.')
    return treasure


@task
def claim(treasure: str) -> None:
    """Done for you. Hand a find to the vault: a side effect."""
    print(f'  {treasure.capitalize()} goes to the vault.')
    vault.finds.append(treasure)


@entrypoint(checkpointer=InMemorySaver())
def hunt(places: list[str], previous: int | None) -> entrypoint.final[dict, int]:
    """Dig at each place in turn, and claim each find.

    1. For each place, in order: treasure = dig(place).result().
       If there's a treasure, claim(treasure).result(), and add it to a
       list of today's finds.
    2. previous is the total saved by the last hunt on this thread, or
       None on the first. The new total is that (or 0) plus today's finds.
    3. Return entrypoint.final(value={'found': today's finds, 'total': the new total},
       save=the new total), so the next hunt gets the total as previous."""
    found = []
    for place in places:
        treasure = dig(place).result()
        if treasure:
            claim(treasure).result()
            found.append(treasure)

    total = (previous or 0) + len(found)
    return entrypoint.final(value={'found': found, 'total': total}, save=total)


def main() -> None:
    config = {'configurable': {'thread_id': 'hunter-wren'}}
    shovel.breaks_at = 'crypt'
    try:
        hunt.invoke(MAP, config)
    except ShovelBroke:
        print('  A new shovel. Carrying on...')
        result = hunt.invoke(None, config)

    print(f'Found today: {", ".join(result["found"])}. Total so far: {result["total"]}.')
    print(f'Places dug: {", ".join(shovel.dug)}.')
    print(f'In the vault: {", ".join(vault.finds)}.\n')

    print('The next day, at the bridge:')
    result = hunt.invoke(['bridge'], config)
    print(f'Found today: {", ".join(result["found"])}. Total so far: {result["total"]}.')
    print(f'In the vault: {", ".join(vault.finds)}.')


if __name__ == '__main__':
    main()
