from closet import Closet, Garment


CATEGORIES = ["top", "bottom", "shoes", "jacket", "accessory"]
CLOSET_PATH = "closet.json"


# Prompt until the user enters one of the fixed category names.
def get_category():
    while True:
        category = input("Category (top, bottom, shoes, jacket, accessory): ")
        if category.lower() in CATEGORIES:
            return category.lower()
        print("Please enter a valid category.")


# Read garment details, add it to the closet, and save the change.
def add_garment(closet):
    name = input("Name: ")
    category = get_category()
    color = input("Color: ")
    season = input("Season: ")

    closet.add(Garment(name, category, color, season))
    closet.save(CLOSET_PATH)
    print("Garment added.")


# Convert an empty search answer to None, so that filter is skipped.
def get_optional_filter(prompt):
    value = input(prompt)
    if value == "":
        return None
    return value


# Ask for optional filters and print every matching garment.
def search_garments(closet):
    name = get_optional_filter("Name (press Enter to skip): ")
    category = get_optional_filter("Category (press Enter to skip): ")
    color = get_optional_filter("Color (press Enter to skip): ")
    season = get_optional_filter("Season (press Enter to skip): ")

    matches = closet.search(name, category, color, season)
    if matches == []:
        print("No garments found.")
        return

    for garment in matches:
        print(garment)


# Repeat the menu until the user chooses quit.
def main():
    closet = Closet.load(CLOSET_PATH)

    while True:
        print("\n1. Add garment")
        print("2. List garments")
        print("3. Search garments")
        print("4. Quit")
        choice = input("Choose an option: ")

        if choice == "1":
            add_garment(closet)
        elif choice == "2":
            closet.list_all()
        elif choice == "3":
            search_garments(closet)
        elif choice == "4":
            break
        else:
            print("Please choose 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()
