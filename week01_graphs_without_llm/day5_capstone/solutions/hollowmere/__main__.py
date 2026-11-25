"""Play Hollowmere.

    uv run python -m hollowmere

For now this only creates your hero. It grows as the course goes on.
You don't need to change this file.
"""

from hollowmere.character import create_hero

CLASSES = ["warrior", "mage", "rogue"]


def main() -> None:
    print("Welcome to Hollowmere.\n")
    name = input("What is your name, traveller? ").strip() or "Nobody"

    hero_class = ""
    while hero_class not in CLASSES:
        hero_class = input(f"Choose your path ({', '.join(CLASSES)}): ").strip().lower()

    while True:
        hero = create_hero(name, hero_class)
        print()
        print(hero["sheet"])
        print()
        if input("Keep this hero? (y/n) ").strip().lower().startswith("y"):
            break

    print(f"\nFarewell for now, {hero['name']} {hero['title']}. Your adventure begins next week.")


if __name__ == "__main__":
    main()
