"""Play Lanternfell.

    uv run -m lanternfell

Choose a save slot, then find your way to the Watchtower. The game saves
after every turn, so you can quit and carry on later, and type undo to
take back a turn. From week 7 the game master asks you before anything
risky, and when the story needs a real choice. Without a model set up in
.env, the game still works, with week 3's plain commands.
You don't need to change this file.
"""

from lanternfell.adventure import SHOP, start_adventure
from lanternfell.character import create_hero
from lanternfell.choices import answer, build_graph, play, show_question, waiting_question
from lanternfell.explore import MAP, start_exploring
from lanternfell.llm import get_model
from lanternfell.saves import load_game, new_game, open_saves, save_slots, undo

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


def choose_hero() -> dict:
    """Ask for a name and a class, and roll heroes until the player keeps one."""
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
            return hero


def main() -> None:
    print('Welcome to Lanternfell.\n')
    checkpointer = open_saves()
    graph = build_graph(checkpointer)

    slots = save_slots(checkpointer)
    if slots:
        print('Saved games:', ', '.join(slots))

    slot = input('Which save slot? Type a new name to start a new game: ').strip() or 'default'

    explorer = load_game(graph, slot)
    if explorer:
        print(f'\nWelcome back. {explorer['log'][0]}')
    else:
        explorer = start_exploring(start_adventure(choose_hero()))
        new_game(graph, slot, explorer)
        print()
        print(explorer['log'][0])

    try:
        model = get_model()
    except ValueError as error:
        model = None
        print(f'\n{error}')
        print('Playing without the game master, using plain commands.')

    print('Find your way to the Watchtower. Walk with go, like: go north, or go n e.')
    prices = ', '.join(f'{item} ({price} gold)' for item, price in SHOP.items())
    print(f'You can also buy ({prices}), search, use <item> and rest.')
    if model:
        print('Or just say what you want to do, like: buy a torch, then head into the woods.')
        print('The game master will ask you before anything risky.')

    print('Type undo to take back a turn, and quit to stop. The game saves as you go.')

    # A question can still be waiting from last time you played.
    question = waiting_question(graph, slot)
    if question:
        print(f'\nThe game master is still waiting for your answer:\n{show_question(question)}')

    while True:
        print()
        if question:
            # The turn is paused on a question. Whatever you type answers it.
            reply = input('? ').strip()
            if reply.lower() in ('quit', 'q'):
                break

            print(answer(graph, slot, reply, model))
        else:
            if explorer['status'] == 'exploring':
                print(describe(explorer))
            else:
                print('This adventure is over. Type undo to go back a turn, or quit.')

            action = input('> ').strip()
            if action.lower() in ('quit', 'q'):
                break

            if action.lower() == 'undo':
                print(undo(graph, slot))
            elif explorer['status'] == 'exploring':
                print(play(graph, slot, action, model))

        explorer = load_game(graph, slot)
        question = waiting_question(graph, slot)

    if question:
        print('\nFarewell. The question will be waiting when you come back.')
    else:
        print(f'\nFarewell. Your game is saved in the slot {slot!r}, on turn {explorer['turn']}.')


if __name__ == '__main__':
    main()
