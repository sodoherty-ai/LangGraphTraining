"""Play Lanternfell.

    uv run -m lanternfell

Create a hero, then explore: buy things, search, use items and rest.
You don't need to change this file.
"""

from lanternfell.adventure import SHOP, start_adventure, take_turn
from lanternfell.character import create_hero

CLASSES = ['warrior', 'mage', 'rogue']


def describe(adventurer: dict) -> str:
    """One status line, like 'HP 18 | Gold 44 | potion x2, staff x1'."""
    items = ', '.join(f'{item} x{count}' for item, count in adventurer['inventory'].items())
    return f'HP {adventurer['hp']} | Gold {adventurer['gold']} | {items or 'an empty bag'}'


def main() -> None:
    print('Welcome to Lanternfell.\n')
    name = input('What is your name, traveller? ').strip() or 'Nobody'

    hero_class = ''
    while hero_class not in CLASSES:
        hero_class = input(f'Choose your path ({', '.join(CLASSES)}): ').strip().lower()

    while True:
        hero = create_hero(name, hero_class)
        print()
        print(hero['sheet'])
        print()
        if input('Keep this hero? (y/n) ').strip().lower().startswith('y'):
            break

    adventurer = start_adventure(hero)
    print()
    print(adventurer['log'][0])
    prices = ', '.join(f'{item} ({price} gold)' for item, price in SHOP.items())
    print(f'The shop sells: {prices}.')
    print('Type buy <item>, search, use <item> or rest. Type quit to stop.')

    while True:
        print()
        print(describe(adventurer))
        action = input('> ').strip()
        if action.lower() in ('quit', 'q'):
            break

        lines_before = len(adventurer['log'])
        adventurer = take_turn(adventurer, action)
        for line in adventurer['log'][lines_before:]:
            print(line)

    print(f'\nFarewell for now, {hero['name']}. You lasted {adventurer['turn']} turns.')


if __name__ == '__main__':
    main()
