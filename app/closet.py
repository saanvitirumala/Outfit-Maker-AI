import json


CATEGORIES = ["top", "bottom", "shoes", "jacket", "accessory"]


DEFAULT_MODES = [
    "casual",
    "school",
    "business",
    "formal",
    "gym",
    "party",
    "date night",
    "vacation",
]


# Normalize one mode string for comparison.
def clean_mode(text):
    return " ".join(text.split()).lower()


# Parse comma-separated mode text into lowercase modes.
def parse_modes(text):
    modes = []
    for piece in text.split(","):
        mode = clean_mode(piece)
        if not mode:
            continue
        if mode not in modes:
            modes.append(mode)
    return modes


# Return modes not already known, preserving order and removing repeats.
def find_new_modes(modes, known):
    new_modes = []
    for mode in modes:
        if mode not in known and mode not in new_modes:
            new_modes.append(mode)
    return new_modes


class Garment:
    # Keep the display name as typed, but normalize searchable fields.
    def __init__(self, name, category, color, season, modes=None, garment_id=None, photo=None):
        self.name = name
        self.category = category.lower()
        self.color = color.lower()
        self.season = season.lower()
        self.id = garment_id
        self.photo = photo
        if modes is None:
            modes = []
        self.modes = [clean_mode(mode) for mode in modes]

    # Return a readable description of the garment.
    def __str__(self):
        description = f"{self.name} ({self.category}, {self.color}, {self.season})"
        if self.modes:
            description += f" [modes: {', '.join(self.modes)}]"
        return description

    # Return JSON-compatible data containing all garment fields.
    def to_dict(self):
        return {
            "name": self.name,
            "category": self.category,
            "color": self.color,
            "season": self.season,
            "modes": list(self.modes),
        }

    # Use cls so subclasses can also build themselves from dictionary data.
    @classmethod
    def from_dict(cls, data):
        return cls(
            data["name"],
            data["category"],
            data["color"],
            data["season"],
            data.get("modes"),
        )


def garment_from_data(data):
    if not isinstance(data, dict):
        raise ValueError("garment data must be an object.")

    fields = {}
    for field in ("name", "category", "color", "season"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} is required.")
        fields[field] = value.strip()

    fields["category"] = fields["category"].lower()
    if fields["category"] not in CATEGORIES:
        raise ValueError(f"category must be one of: {', '.join(CATEGORIES)}.")

    modes = data.get("modes", [])
    if not isinstance(modes, list) or not all(
        isinstance(mode, str) for mode in modes
    ):
        raise ValueError("modes must be a list of text values.")

    cleaned_modes = []
    for mode in modes:
        cleaned_mode = clean_mode(mode)
        if cleaned_mode and cleaned_mode not in cleaned_modes:
            cleaned_modes.append(cleaned_mode)

    return Garment(
        fields["name"],
        fields["category"],
        fields["color"],
        fields["season"],
        cleaned_modes,
    )


class Closet:
    # Initialize an empty collection of garments.
    def __init__(self):
        self.garments = []

     # Add a garment to the collection.
    def add(self, garment):
        self.garments.append(garment)

    # Return default modes followed by custom modes found in the closet.
    def known_modes(self):
        known = DEFAULT_MODES.copy()
        for garment in self.garments:
            known.extend(find_new_modes(garment.modes, known))
        return known

    # A None filter is ignored; name uses substring matching, and other fields match exactly.
    def search(self, name=None, category=None, color=None, season=None, mode=None):
        matches = []
        for garment in self.garments:
            if name is not None and name.lower() not in garment.name.lower():
                continue
            if category is not None and garment.category != category.lower():
                continue
            if color is not None and garment.color != color.lower():
                continue
            if season is not None and garment.season != season.lower():
                continue
            if mode is not None and clean_mode(mode) not in garment.modes:
                continue
            matches.append(garment)
        return matches

    # Save the garment dictionaries as a JSON list.
    def save(self, path):
        with open(path, "w", encoding="utf-8") as file:
            data = [garment.to_dict() for garment in self.garments]
            json.dump(data, file, indent=4)

    # Load a saved closet, or return an empty closet when the file does not exist.
    @classmethod
    def load(cls, path):
        closet = cls()
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return closet

        for garment_data in data:
            closet.add(Garment.from_dict(garment_data))
        return closet

