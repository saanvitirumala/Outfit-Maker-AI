# Outfit Maker Developer Reference

By Saanvi. Last updated December 19, 2026.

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
| --- | --- |
| Operating system | Windows |
| Python | 3.15.3 |
| Editor | Visual Studio Code with the Microsoft Python extension |
| AI assistant | GitHub Copilot (Copilot Free now, Copilot Student after approval) |
| Virtual environment | `.venv` in the project root |

### First-time setup

1. Install Python from python.org. Check “Add python.exe to PATH” during install.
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
    .venv/            private Python environment (not committed)
    closet.py         data model: Garment and Closet
    test_closet.py    demonstration script for closet.py
    main.py           planned: terminal menu
    closet.json       planned: saved closet data (created on first save)
```

## 4. Module reference: closet.py

This module holds the data model. It has no input or output code, so the future menu and the future Flask app can both import it.

### class Garment

Represents one piece of clothing.

```python
Garment(name, category, color, season)
```

| Field | Type | Meaning |
| --- | --- | --- |
| name | str | Display name, stored exactly as typed |
| category | str | One of top, bottom, shoes, jacket, accessory. Stored in lowercase |
| color | str | Stored in lowercase |
| season | str | For example fall, summer, winter. Stored in lowercase |

Methods:

- `__str__()` returns a readable line such as `Blue denim jacket (jacket, blue, fall)`. It plays the same role as `toString()` in Java.
- `to_dict()` returns a dictionary with the four fields as keys. The result can be written to JSON.
- `Garment.from_dict(data)` is a class method. It builds a Garment from a dictionary with the same four keys. It uses `cls` instead of the class name so subclasses also work.

### class Closet

Holds a collection of garments.

```python
Closet()
```

Field:

- `garments` is a list of Garment objects. It starts empty.

Methods:

- `add(garment)` appends a garment to the list.
- `search(name=None, category=None, color=None, season=None)` returns a new list of garments that match every filter given.

Search rules:

- A filter set to `None` is ignored.
- `name` matches by substring, ignoring case. Searching “denim” finds “Blue denim jacket”.
- `category`, `color` and `season` must match exactly, ignoring case, because stored values are lowercase.
- Search never changes the closet.

Planned methods:

- `save(path)` writes all garments to a JSON file.
- `Closet.load(path)` reads a JSON file and returns a new Closet. A missing file will produce an empty closet.
- `list_all()` prints numbered garments.

## 5. Data format: closet.json

The closet is saved as a JSON list. Each item is one garment, written by `to_dict()`.

```json
[
  {"name": "Blue denim jacket", "category": "jacket", "color": "blue", "season": "fall"},
  {"name": "Black jeans", "category": "bottom", "color": "black", "season": "fall"}
]
```

The file is created by the first save. It is replaced by a SQLite database in Project 3.

## 6. Testing

`test_closet.py` builds a closet of four sample garments and prints the results of two searches. It is a demonstration, so a person has to read the output and judge it.

Planned improvement: replace printed output with `assert` checks, then move to pytest in Project 2 so one command runs every check.

## 7. Design decisions

| Decision | Reason |
| --- | --- |
| Lowercase category, color and season when a Garment is created | Search is then case-insensitive without extra work at every call site |
| Keep `name` as typed | The name is shown to the user, so its capitalization should be preserved |
| Name search uses substring matching | The closet search feature needs to find partial words |
| `search` returns a new list | Callers can change the results without changing the closet |
| Data model kept free of input and output | The same classes will serve the menu, tests and web app |
| Start with rules for outfit generation, not AI | Rules are free, testable and explainable. AI can refine them later |

## 8. Known limitations

- Category is not validated. A typo such as “jackt” is accepted. Validation is planned for the menu and later for web form dropdowns.
- Color and season are free text, so “navy” and “dark blue” are different values.
- Garments have no unique ID yet. IDs will arrive with the database.
- Nothing is saved yet, so the closet resets when the program ends.

## 9. Roadmap

| Step | Content | Status |
| --- | --- | --- |
| Project 1 | Closet command-line program: model, search, JSON save and load, menu | In progress |
| Project 2 | Outfit rules engine with pytest | Planned |
| Project 3 | Flask and SQLite closet web page | Planned |
| Project 4 | Weather API for the Today’s Outfit card | Planned |
| Project 5 | Photo tagging with a vision AI API | Planned |
| Integration | Combine all pieces into one web app | Planned |

### Project 1 checklist

- [x] Garment class
- [x] Closet class with add and search
- [x] to\_dict and from\_dict
- [x] Demonstration script
- [ ] save and load
- [ ] list\_all
- [ ] Menu loop in main.py
- [ ] Input validation for category
- [ ] Search from user input
- [ ] Save after every change

## 10. Glossary

- **Virtual environment:** a private copy of Python and its packages for one project.
- **JSON:** a text format built from dictionaries and lists.
- **Class method:** a method that belongs to the class itself and receives `cls` instead of `self`.
- **Substring:** a piece of a string, such as “denim” inside “Blue denim jacket”.
- **Assert:** a statement that stops the program with an error if a condition is false.
