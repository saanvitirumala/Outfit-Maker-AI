# Outfit Maker Developer Reference

By Saanvi. Last updated December 20, 2026.

This is a living reference for the Outfit Maker app. It records what exists, how it works, and why it was built that way. It is updated after each piece of the project is finished.

## 1. Project overview

Outfit Maker is a wardrobe app. A user adds the clothes they own, the app organizes and tags them, and it builds outfits from what they already have. The idea comes from the Outfit Maker pitch deck.

### Version 1 scope

- Add garments, first by typing, later from photos.
- Auto-tag garments with a vision AI model.
- Search the closet by name, category, color and season.
- Generate outfits by mode (Casual, Business, Formal, Gym, and others) and by weather.
- Save favorite outfits.

### Out of scope for version 1

Virtual try-on, retailer and affiliate links, friend ratings, trend alerts and laundry tracking. Each of these is large enough to be its own project.

### Planned stack

- Python for all application logic.
- Flask for the web layer.
- SQLite for storage, replacing the JSON file.
- Plain HTML and CSS for pages.
- A vision AI API for photo tagging.

## 2. Development environment

| Item | Value |
|---|---|
| Operating system | Windows |
| Python | 3.15.3 |
| Editor | Visual Studio Code with the Microsoft Python extension |
| AI assistant | GitHub Copilot (Copilot Free now, Copilot Student after approval) |
| Virtual environment | `.venv` in the project root |
| Testing | pytest 9.2.0, installed in .venv |

### First-time setup

1. Install Python from python.org. Check "Add python.exe to PATH" during install.
2. Open the project folder in VS Code and trust the folder.
3. Create the virtual environment: `python -m venv .venv`
4. Activate it in PowerShell: `.venv\Scripts\Activate.ps1`
5. Confirm the prompt starts with `(.venv)`.

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

### Running code

Run a file from the project root with `python filename.py`. The play button in VS Code does the same thing and also activates the virtual environment.

### Notes on the environment

- Python 3.15 is very new. If a package fails to install, try an older Python version.
- The project sits inside OneDrive. If syncing causes lag, move it to a folder outside OneDrive.
- Project code must live in the project root, never inside `.venv`. That folder is managed by Python.

## 3. Project structure

```
Outfit Maker AI/
    .venv/                private Python environment
    app/
        closet.py         data model: Garment and Closet
        outfits.py        outfit builder and color rules
        main.py           terminal menu
        test_closet.py    pytest tests for closet.py
        test_outfits.py   pytest tests for outfits.py
        test_main.py      pytest tests for search filter parsing
        closet.json       saved closet data
```

## 4. Module reference

### closet.py

This module holds the data model. It has no input or output code, so the menu and the future Flask app can both import it.

### Module-level helpers

- `DEFAULT_MODES` is the list of built-in modes: casual, school, business, formal, gym, party, date night, vacation.
- `clean_mode(text)` trims the text, squeezes repeated inner spaces to one, and lowercases it. `Garment` and the parser both use it, so one rule decides what counts as the same mode.
- `parse_modes(text)` splits comma-separated text into cleaned modes. It skips empty pieces and repeats and keeps the order typed. It accepts any mode name, so users can create their own.
- `find_new_modes(modes, known)` returns the modes that are not in `known`, once each, in their original order.

### class Garment

Represents one piece of clothing.

```python
Garment(name, category, color, season, modes=None)
```

| Field | Type | Meaning |
|---|---|---|
| name | str | Display name, stored exactly as typed |
| category | str | One of top, bottom, shoes, jacket, accessory. Stored in lowercase |
| color | str | Stored in lowercase |
| season | str | For example fall, summer, winter. Stored in lowercase |
| modes | list of str | Occasions the garment suits, such as casual or gym. Cleaned by clean_mode. Defaults to an empty list |

Methods:

- `__str__()` returns a readable line such as `Blue denim jacket (jacket, blue, fall)`. When the garment has modes, it adds ` [modes: casual, school]`.
- `to_dict()` returns a dictionary with all five fields. The modes list is copied, so changing the result does not change the garment.
- `Garment.from_dict(data)` is a class method. It builds a Garment from a dictionary. The `modes` key is optional, so files saved before modes existed still load, with an empty list. It uses `cls` so subclasses also work.

### class Closet

Holds a collection of garments.

```python
Closet()
```

Field:

- `garments` is a list of Garment objects. It starts empty.

Methods:

- `add(garment)` appends a garment to the list.
- `known_modes()` returns the default modes followed by any custom modes found on garments in the closet, without repeats.
- `search(name=None, category=None, color=None, season=None, mode=None)` returns a new list of garments that match every filter given.

Search rules:

- A filter set to `None` is ignored.
- `name` matches by substring, ignoring case. Searching "denim" finds "Blue denim jacket".
- `category`, `color` and `season` must match exactly, ignoring case, because stored values are lowercase.
- `mode` matches when the cleaned mode appears in the garment's modes list, ignoring case.
- Search never changes the closet.

Persistence:

- `save(path)` writes every garment as a dictionary into a JSON list, using UTF-8 and 4-space indentation.
- `Closet.load(path)` is a class method. It returns a new Closet filled from the file. If the file does not exist, it returns an empty Closet. If the file holds invalid JSON, it raises `json.JSONDecodeError` and leaves the decision to the caller.

### main.py

This is the terminal menu. It imports from closet.py and outfits.py, loads the saved closet on startup, and repeats a menu until the user quits.

Constants:

- `CATEGORIES` is imported from closet.py. It is the list of valid categories: top, bottom, shoes, jacket, accessory.
- `CLOSET_PATH` points to `closet.json` in the same folder as main.py. It is built from `Path(__file__).parent`, so it does not depend on where the program is run from.
- `SEARCH_FIELDS` is the list of fields a search line may name: name, category, color, season, mode.
- `BOLD`, `CYAN` and `RESET` are terminal escape codes used to style the menu.

Functions:

| Function | Purpose |
|---|---|
| get_category() | Asks until the user types a valid category, then returns it in lowercase |
| get_required(prompt) | Asks until the user types non-empty text, with spaces trimmed. Used for name, color and season |
| get_modes(closet) | Shows the known modes and reads a comma-separated line. For each new mode it asks whether to create it. If any answer is no, it asks for the modes again |
| add_garment(closet) | Asks for name, category, color, season and modes, adds the garment, then saves |
| get_optional_filter(prompt) | Returns the typed text, or None if the user pressed Enter |
| parse_search_filters(text) | Turns one line of search text into a dictionary of filters. Plain text becomes a name filter. Comma-separated field=value pairs set the named filters. Raises ValueError for an unknown field, a missing value, or a piece without an equals sign |
| display_garments(garments, empty_message) | Prints a numbered list of garments, or the empty message when the list is empty |
| search_garments(closet) | Reads one line of search text, parses it, runs search and prints the matches. It prints the error message if parsing fails |
| build_outfit_for_mode(closet) | Shows the known modes, asks for a mode, builds an outfit, and prints it or the reason none could be built |
| display_menu() | Prints the menu with bold headings |
| main() | Loads the closet, stops with a message if the file holds invalid JSON, then runs the menu loop |

Menu loop: a `while True` loop shows five options (add, browse, search, build outfit, quit) and reads a choice with `input()`. Each option accepts its number or a shortcut word. Choosing quit ends the loop with `break`. Any other input prints a message and shows the menu again.

Saving: the closet is saved after every add, so closing the window loses nothing.

### outfits.py

This module builds outfits from a closet. It has no input or output code. Each function takes a Closet and returns data.

Constants:

- `REQUIRED_SLOTS` is `["top", "bottom", "shoes"]`. Each slot is a garment category.
- `NEUTRAL_COLORS` lists the colors that go with anything: black, white, gray, grey, beige, navy, tan.

Functions:

| Function | Purpose |
|---|---|
| colors_clash(first, second) | True when both garments have non-neutral colors and the colors differ |
| is_valid_outfit(outfit) | True when no pair of garments in the outfit clashes. It checks every pair once with itertools.combinations |
| build_outfit(closet, mode, rng=random) | Returns a dictionary with one garment per slot, all tagged for the mode, or None if no valid outfit exists |
| missing_slots(closet, mode) | Returns the slots that have no garment for the mode |
| explain_no_outfit(closet, mode) | Returns a sentence saying which slots have no garments, or that every combination clashes in color |
| format_outfit(outfit) | Returns the outfit as text, one line per slot, such as `Top: White tee (white)` |

How build_outfit works:

1. For each slot, search the closet by category and mode. If any slot has no candidates, return None.
2. Build every combination with `itertools.product`, one garment per slot, as a dictionary keyed by slot name.
3. Keep only the combinations that pass `is_valid_outfit`.
4. Return None if none remain. Otherwise return one chosen with `rng.choice`.

The `rng` argument defaults to the random module. Tests pass `random.Random(seed)` to get repeatable results.

## 5. Data format: closet.json

The closet is saved as a JSON list. Each item is one garment, written by `to_dict()`.

```json
[
  {"name": "Blue denim jacket", "category": "jacket", "color": "blue", "season": "fall", "modes": ["casual"]},
  {"name": "Black jeans", "category": "bottom", "color": "black", "season": "fall", "modes": []}
]
```

The file is created by the first save. It is replaced by a SQLite database in Project 3. It sits in the same folder as main.py. Files saved before modes existed have no modes key and load with an empty list.

## 6. Testing

Tests live next to the code in the app folder: `test_closet.py` for closet.py, `test_outfits.py` for outfits.py, and `test_main.py` for search filter parsing. Helpers such as `make_closet()`, `make_wardrobe()` and `make_two_top_wardrobe()` build the sample closets the tests share. Run all tests with `pytest`.

The 40 tests cover closet search and mode handling, saving and loading through a temporary file, search filter parsing, and the outfit builder. The outfit tests check that the mode filter works, that a missing slot returns None, that a fixed seed repeats a choice, that every top can be chosen, the color clash rules, the explanations for a failed build, and the outfit text. Break-it checks were used on the outfit tests: each one fails when the code it protects is broken. The menu code in main.py has no automated tests.

## 7. Design decisions

| Decision | Reason |
|---|---|
| Lowercase category, color and season when a Garment is created | Search is then case-insensitive without extra work at every call site |
| Keep `name` as typed | The name is shown to the user, so its capitalization should be preserved |
| Name search uses substring matching | The closet search feature needs to find partial words |
| `search` returns a new list | Callers can change the results without changing the closet |
| Data model kept free of input and output | The same classes will serve the menu, tests and web app |
| Start with rules for outfit generation, not AI | Rules are free, testable and explainable. AI can refine them later |
| Category is validated in the menu against a fixed list | Bad input is caught where the user types it. Web forms will use a dropdown instead |
| An empty search answer becomes None | search already ignores any filter that is None |
| The closet is saved after every add | Closing the window by accident loses nothing |
| A damaged data file is handled in main(), not in load() | The model reports the problem and the menu decides to stop, so a later save cannot overwrite the damaged file |
| Modes are free text, cleaned by one function (clean_mode) | Users can create their own modes, and "Date Night" and "date night" count as the same mode |
| Known modes are the defaults plus modes used by garments in the closet | No separate saved list, so closet.json stays the only source of data |
| A new mode needs a yes from the user | A typo cannot quietly create a mode |
| An outfit is a dictionary keyed by slot name | It reads directly, as outfit["top"], and converts to JSON for the web app |
| build_outfit returns None when no outfit is possible | A small closet is normal, not a program error. A separate function explains why |
| build_outfit takes an rng argument that defaults to the random module | Tests pass a seeded random.Random to get repeatable results |
| Every combination is built, then the valid ones are filtered and one is chosen at random | A valid outfit is found whenever one exists, instead of failing on an unlucky first pick |
| Neutral colors never clash | A short fixed list keeps the color rule simple and testable |

## 8. Known limitations

- `Garment` does not check its category. Only the menu does, so code that builds a Garment directly can store a bad value such as "jackt".
- `Garment` does not remove repeated or empty modes. Only `parse_modes` does.
- Custom modes work as tags. The outfit rules cannot know what a custom mode means.
- A mode exists only while some garment uses it, because known modes are read from the closet.
- Color and season are free text, so "navy" and "dark blue" are different values.
- Outfits use only a top, bottom and shoes. Jackets and accessories are not included yet.
- The color rule uses a short fixed list of neutrals. It does not know that some bright colors go together.
- Outfits ignore season and weather. Garments with the season "all" are not treated specially yet.
- `build_outfit` builds every combination, which grows quickly for a very large closet.
- Outfits are not saved yet.
- The menu code in main.py has no automated tests.
- Garments have no unique ID yet. IDs will arrive with the database.

## 9. Roadmap

| Step | Content | Status |
|---|---|---|
| Project 1 | Closet command-line program: model, search, JSON save and load, menu | Complete |
| Project 2 | Outfit rules engine with pytest | Complete |
| Project 3 | Flask and SQLite closet web page | Planned |
| Project 4 | Weather API for the Today's Outfit card | Planned |
| Project 5 | Photo tagging with a vision AI API | Planned |
| Integration | Combine all pieces into one web app | Planned |

### Project 1 checklist

- [x] Garment class
- [x] Closet class with add and search
- [x] to_dict and from_dict
- [x] Demonstration script
- [x] save and load
- [x] list_all
- [x] Menu loop in main.py
- [x] Input validation for category
- [x] Search from user input
- [x] Save after every change

### Project 2 checklist

- [x] pytest set up and used test-first
- [x] Modes on garments, including custom modes
- [x] Search filter parsing
- [x] build_outfit with random choice and seeded tests
- [x] Color clash rules
- [x] Explanation when no outfit can be built
- [x] Outfit display and menu option

## 10. Glossary

- **Virtual environment:** a private copy of Python and its packages for one project.
- **JSON:** a text format built from dictionaries and lists.
- **Class method:** a method that belongs to the class itself and receives `cls` instead of `self`.
- **Substring:** a piece of a string, such as "denim" inside "Blue denim jacket".
- **Assert:** a statement that stops the program with an error if a condition is false.
- **Mode:** an occasion such as casual or gym. A garment can suit several modes.
- **Tag:** a label attached to an item. Custom modes work as tags.
- **Mutable default argument:** a default value such as `[]` that is created once and shared by every call. Use `None` and build a fresh list inside instead.
- **Test-first:** writing a failing test before the code that makes it pass.
- **Seed:** a number that makes a random generator repeat the same choices. Tests use it to check random code.
- **Combinations:** `itertools.product` gives every way to pick one item from each list. `itertools.combinations` gives every pair from one list.
