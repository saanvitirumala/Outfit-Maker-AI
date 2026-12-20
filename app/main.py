import json
from pathlib import Path

from closet import (
    CATEGORIES,
    Closet,
    Garment,
    find_new_modes,
    parse_modes,
)


BASE_DIR = Path(__file__).parent
CLOSET_PATH = BASE_DIR / "closet.json"


# Prompt until the user enters one of the fixed category names.
def get_category():
    while True:
        category = input(
            f"Category ({', '.join(CATEGORIES)}): "
        ).strip()
        if category.lower() in CATEGORIES:
            return category.lower()
        print("Please enter a valid category.")


# Prompt until the user enters non-empty text.
def get_required(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Please enter a value.")


# Prompt for modes and confirm any custom modes before returning them.
def get_modes(closet):
    known = closet.known_modes()
    print("Known modes:", ", ".join(known))

    while True:
        text = input("Modes (comma-separated, press Enter for none): ").strip()
        modes = parse_modes(text)
        new_modes = find_new_modes(modes, known)
        if not new_modes:
            return modes

        accepted = True
        for mode in new_modes:
            answer = input(f"Create '{mode}'? (y/n): ").strip().lower()
            if answer == "y":
                known.append(mode)
            else:
                accepted = False

        if accepted:
            return modes
        print("Modes not added. Please enter modes again.")


# Read garment details, add it to the closet, and save the change.
def add_garment(closet):
    name = get_required("Name: ")
    category = get_category()
    color = get_required("Color: ")
    season = get_required("Season: ")
    modes = get_modes(closet)

    closet.add(Garment(name, category, color, season, modes=modes))
    closet.save(CLOSET_PATH)
    print("Garment added.")


# Convert an empty search answer to None, so that filter is skipped.
def get_optional_filter(prompt):
    value = input(prompt).strip()
    if value == "":
        return None
    return value


# Print a numbered list of garments for the command-line interface.
def display_garments(garments, empty_message="Your closet is empty."):
    if not garments:
        print(empty_message)
        return

    for number, garment in enumerate(garments, 1):
        print(f"{number}. {garment}")


# Ask for optional filters and print every matching garment.
def search_garments(closet):
    name = get_optional_filter("Name (press Enter to skip): ")
    category = get_optional_filter("Category (press Enter to skip): ")
    color = get_optional_filter("Color (press Enter to skip): ")
    season = get_optional_filter("Season (press Enter to skip): ")
    mode = get_optional_filter("Mode (press Enter to skip): ")

    matches = closet.search(
        name=name,
        category=category,
        color=color,
        season=season,
        mode=mode,
    )
    empty_message = (
        "Your closet is empty."
        if not closet.garments
        else "No garments found."
    )
    display_garments(matches, empty_message)


# Repeat the menu until the user chooses quit.
def main():
    try:
        closet = Closet.load(CLOSET_PATH)
    except json.JSONDecodeError as error:
        print(f"Could not load closet: invalid JSON in {CLOSET_PATH}.")
        print(error)
        return

    while True:
        print("\n1. Add garment")
        print("2. List garments")
        print("3. Search garments")
        print("4. Quit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            add_garment(closet)
        elif choice == "2":
            display_garments(closet.garments)
        elif choice == "3":
            search_garments(closet)
        elif choice == "4":
            break
        else:
            print("Please choose 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()
