"""Play Lanternfell.

    uv run -m lanternfell

Create a hero, then find your way to the Watchtower. From week 4 you can
type whatever you like, and a narrator tells the story. Without a model
set up in .env, the game still works, with last week's plain commands.
You don't need to change this file.
"""

from lanternfell import narrator
from lanternfell.adventure import SHOP, start_adventure
from lanternfell.character import create_hero
from lanternfell.explore import MAP, start_exploring, take_turn
from lanternfell.llm import get_model

CLASSES = ['warrior', 'mage', 'rogue']


def describe(explorer: dict) -> str:
    """Two status lines: where you are and the ways out, then HP, gold and the bag."""
    room = MAP[explorer['room']]
    ways = ', '.join(room['exits']) or 'none'
    items = ', '.join(f'{item} x{count}' for item, count in explorer['inventory'].items())
    return (
        f'You are at {room['name']}. Ways out: {ways}.\n'
        f'HP {explorer['hp']} | Gold {explorer['gold']} | {items or 'an empty bag'}'
    )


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

    try:
        model = get_model()
    except ValueError as error:
        model = None
        print(f'\n{error}')
        print('Playing without the narrator, using plain commands.')

    explorer = start_exploring(start_adventure(hero))
    print()
    print(explorer['log'][0])
    print('Find your way to the Watchtower. Walk with go, like: go north, or go n e.')
    prices = ', '.join(f'{item} ({price} gold)' for item, price in SHOP.items())
    print(f'You can also buy ({prices}), search, use <item> and rest. Type quit to stop.')
    if model:
        print('Or just say what you want to do, like: head into the woods.')

    while explorer['status'] == 'exploring':
        print()
        print(describe(explorer))
        action = input('> ').strip()
        if action.lower() in ('quit', 'q'):
            break

        if model:
            explorer, narration = narrator.take_turn(explorer, action, model)
            print(narration)
        else:
            lines_before = len(explorer['log'])
            explorer = take_turn(explorer, action)
            for line in explorer['log'][lines_before:]:
                print(line)

    print(f'\nFarewell, {hero['name']}. You played {explorer['turn']} turns.')


if __name__ == '__main__':
    main()
