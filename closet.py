import json


class Garment:
    # Keep the display name as typed, but normalize searchable fields.
    def __init__(self, name, category, color, season):
        self.name = name
        self.category = category.lower()
        self.color = color.lower()
        self.season = season.lower()

    # Return a readable description of the garment.
    def __str__(self):
        return f"{self.name} ({self.category}, {self.color}, {self.season})"

    # Return JSON-compatible data containing all four garment fields.
    def to_dict(self):
        return {
            "name": self.name,
            "category": self.category,
            "color": self.color,
            "season": self.season,
        }

    # Use cls so subclasses can also build themselves from dictionary data.
    @classmethod
    def from_dict(cls, data):
        return cls(
            data["name"],
            data["category"],
            data["color"],
            data["season"],
        )


class Closet:
    # Initialize an empty collection of garments.
    def __init__(self):
        self.garments = []

    # Add a garment to the collection.
    def add(self, garment):
        self.garments.append(garment)

    # Print each garment with a one-based number for menu display.
    def list_all(self):
        for number, garment in enumerate(self.garments, 1):
            print(f"{number}. {garment}")

    # A None filter is ignored; name uses substring matching, and other fields match exactly.
    def search(self, name=None, category=None, color=None, season=None):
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

