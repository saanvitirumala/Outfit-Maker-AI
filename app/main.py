import json
import sqlite3
from pathlib import Path

from closet import (
    CATEGORIES,
    Closet,
    Garment,
    clean_mode,
    find_new_modes,
    parse_modes,
)
from outfits import build_outfit, explain_no_outfit, format_outfit
from database import add_garment as save_garment, load_closet


BASE_DIR = Path(__file__).parent
DATABASE_PATH = BASE_DIR / "closet.db"

BOLD = "\033[1m"
CYAN = "\033[96m"
RESET = "\033[0m"

SEARCH_FIELDS = ("name", "category", "color", "season", "mode")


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

    garment = Garment(name, category, color, season, modes=modes)
    closet.add(garment)
    save_garment(DATABASE_PATH, garment)
    print("Garment added.")


# Convert an empty search answer to None, so that filter is skipped.
def get_optional_filter(prompt):
    value = input(prompt).strip()
    if value == "":
        return None
    return value


def parse_search_filters(text):
    filters = {}
    text = text.strip()
    if not text:
        return filters

    pieces = [piece.strip() for piece in text.split(",")]
    if len(pieces) == 1 and "=" not in pieces[0]:
        filters["name"] = pieces[0]
        return filters

    for piece in pieces:
        if "=" not in piece:
            raise ValueError("Use name=... or a comma-separated filter.")
        field, value = (part.strip() for part in piece.split("=", 1))
        if field not in SEARCH_FIELDS:
            raise ValueError(f"Unknown filter: {field}")
        if not value:
            raise ValueError(f"Missing value for {field}.")
        filters[field] = value
    return filters


# Print a numbered list of garments for the command-line interface.
def display_garments(garments, empty_message="Your closet is empty."):
    if not garments:
        print(empty_message)
        return

    for number, garment in enumerate(garments, 1):
        print(f"{number}. {garment}")


# Ask for optional filters and print every matching garment.
def search_garments(closet):
    print("\nSearch by name, or use comma-separated filters:")
    print("name=..., category=..., color=..., season=..., mode=...")
    try:
        filters = parse_search_filters(input("Search: ").strip())
    except ValueError as error:
        print(error)
        return

    matches = closet.search(
        name=filters.get("name"),
        category=filters.get("category"),
        color=filters.get("color"),
        season=filters.get("season"),
        mode=filters.get("mode"),
    )
    empty_message = (
        "Your closet is empty."
        if not closet.garments
        else "No garments found."
    )
    display_garments(matches, empty_message)


def build_outfit_for_mode(closet):
    print("Known modes:", ", ".join(closet.known_modes()))
    mode = clean_mode(get_required("Mode: "))
    outfit = build_outfit(closet, mode)
    if outfit is None:
        print(explain_no_outfit(closet, mode))
    else:
        print(format_outfit(outfit))


def display_menu():
    print(f"\n{BOLD}{CYAN}OUTFIT MAKER{RESET}")
    print(f"{BOLD}CLOSET{RESET}")
    print(f"  {BOLD}1{RESET}  Add garment")
    print(f"  {BOLD}2{RESET}  Browse closet")
    print(f"  {BOLD}3{RESET}  Search closet")
    print(f"{BOLD}OUTFITS{RESET}")
    print(f"  {BOLD}4{RESET}  Build outfit")
    print(f"{BOLD}SYSTEM{RESET}")
    print(f"  {BOLD}5{RESET}  Quit")


# Repeat the menu until the user chooses quit.
def main():
    try:
        closet = load_closet(DATABASE_PATH)
    except (sqlite3.DatabaseError, json.JSONDecodeError) as error:
        print(f"Could not load closet: invalid database at {DATABASE_PATH}.")
        print(error)
        return

    while True:
        display_menu()
        choice = input("\nSelect an option: ").strip().lower()

        if choice in ("1", "a", "add"):
            add_garment(closet)
        elif choice in ("2", "l", "list", "browse"):
            display_garments(closet.garments)
        elif choice in ("3", "s", "search"):
            search_garments(closet)
        elif choice in ("4", "o", "outfit"):
            build_outfit_for_mode(closet)
        elif choice in ("5", "q", "quit"):
            break
        else:
            print("Please select 1, 2, 3, 4, or 5.")


if __name__ == "__main__":
    main()
