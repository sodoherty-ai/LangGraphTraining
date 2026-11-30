"""Play Grafholt.

    uv run -m grafholt

Choose a save slot, then find your way to the Watchtower. The game saves
after every turn, so you can quit and carry on later, and type undo to
take back a turn. From week 7 the game master asks you before anything
risky, and when the story needs a real choice. From week 8 the innkeeper
remembers your hero by name, even in a new save slot, and the game master
keeps the story so far. From week 11 you can ask the rules expert a
question at any time: end it with a question mark. Without a model set
up in .env, the game still works, with week 3's plain commands, and a
question shows the rules that match best. From week 12 you can talk to
the regulars at the Lantern Inn, by the North Gate: type say, then your
words.
You don't need to change this file.
"""

from grafholt.adventure import SHOP, start_adventure
from grafholt.character import create_hero
from grafholt.choices import answer, show_question, waiting_question
from grafholt.embeddings import get_embeddings
from grafholt.explore import MAP, start_exploring
from grafholt.llm import get_model
from grafholt.memory import greet, new_game, open_memories
from grafholt.rules import open_rulebook
from grafholt.saves import load_game, open_saves, save_slots, undo
from grafholt.world import WorldContext, build_graph, is_question, play

CLASSES = ['warrior', 'mage', 'rogue']


def describe(explorer: dict) -> str:
    """Two status lines: where you are and the ways out, then HP, gold and the bag."""
    room = MAP[explorer['room']]
    ways = ', '.join(room['exits']) or 'none'
    items = ', '.join(f'{item} x{count}' for item, count in explorer['inventory'].items())
    return (
        f'You are at {room["name"]}. Ways out: {ways}.\n'
        f'HP {explorer["hp"]} | Gold {explorer["gold"]} | {items or "an empty bag"}'
    )


def choose_hero() -> dict:
    """Ask for a name and a class, and roll heroes until the player keeps one."""
    name = input('What is your name, traveller? ').strip() or 'Nobody'
    hero_class = ''
    while hero_class not in CLASSES:
        hero_class = input(f'Choose your path ({", ".join(CLASSES)}): ').strip().lower()

    while True:
        hero = create_hero(name, hero_class)
        print()
        print(hero['sheet'])
        print()
        if input('Keep this hero? (y/n) ').strip().lower().startswith('y'):
            return hero


def main() -> None:
    print('Welcome to Grafholt.\n')
    checkpointer = open_saves()
    store = open_memories()
    graph = build_graph(checkpointer, store)

    slots = save_slots(checkpointer)
    if slots:
        print('Saved games:', ', '.join(slots))

    slot = input('Which save slot? Type a new name to start a new game: ').strip() or 'default'

    try:
        model = get_model()
    except ValueError as error:
        model = None
        print(f'\n{error}')
        print('Playing without the game master, using plain commands.')

    context = WorldContext(model=model, retriever=open_rulebook(get_embeddings()))

    explorer = load_game(graph, slot)
    if explorer:
        print(f'\nWelcome back. {explorer["log"][0]}')
    else:
        hero = choose_hero()
        explorer = start_exploring(start_adventure(hero))
        new_game(graph, slot, explorer, hero['name'])

        # The innkeeper remembers heroes by name, from any save slot.
        print(f'\nAt the Lantern Inn, by the North Gate:\n{greet(store, hero["name"], model)}')
        print()
        print(explorer['log'][0])

    print('Find your way to the Watchtower. Walk with go, like: go north, or go n e.')
    prices = ', '.join(f'{item} ({price} gold)' for item, price in SHOP.items())
    print(f'You can also buy ({prices}), search, use <item> and rest.')
    if model:
        print('Or just say what you want to do, like: buy a torch, then head into the woods.')
        print('The game master will ask you before anything risky.')

    print('Ask about the rules any time, ending with a question mark, like: how much is a potion?')
    print('At the North Gate, talk to the regulars at the inn with say, like: say Hello, Marta!')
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
            elif explorer['status'] == 'exploring' or is_question(action):
                print(play(graph, slot, action, context))

        explorer = load_game(graph, slot)
        question = waiting_question(graph, slot)

    if question:
        print('\nFarewell. The question will be waiting when you come back.')
    else:
        print(f'\nFarewell. Your game is saved in the slot {slot!r}, on turn {explorer["turn"]}.')


if __name__ == '__main__':
    main()
