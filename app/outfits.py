import itertools
import random


REQUIRED_SLOTS = ["top", "bottom", "shoes"]
JACKET_TEMP_F = 65
ALL_SEASONS = ("all", "any")
NEUTRAL_COLORS = [
    "black",
    "white",
    "gray",
    "grey",
    "beige",
    "navy",
    "tan",
    "off-white",
    "cream",
    "ivory",
]


def colors_clash(first, second):
    first_color = first.color.lower()
    second_color = second.color.lower()
    if first_color in NEUTRAL_COLORS or second_color in NEUTRAL_COLORS:
        return False
    return first_color != second_color


def is_valid_outfit(outfit):
    for first, second in itertools.combinations(outfit.values(), 2):
        if colors_clash(first, second):
            return False
    return True


def seasons_for_temp(temp_f):
    if temp_f < 45:
        return ["winter"]
    if temp_f < 70:
        return ["fall", "spring"]
    return ["summer"]


def matches_season(garment, seasons):
    if seasons is None:
        return True
    garment_season = garment.season.strip().lower()
    allowed = {season.lower() for season in seasons}
    return garment_season in ALL_SEASONS or garment_season in allowed


def _candidates(closet, slot, mode, seasons=None):
    matches = closet.search(category=slot, mode=mode)
    if seasons is None:
        return matches
    return [garment for garment in matches if matches_season(garment, seasons)]


def build_outfit(closet, mode, rng=random, seasons=None, include_jacket=False):
    candidate_lists = []
    for slot in REQUIRED_SLOTS:
        candidates = _candidates(closet, slot, mode, seasons=seasons)
        if not candidates:
            return None
        candidate_lists.append(candidates)

    all_outfits = itertools.product(*candidate_lists)
    valid_outfits = []
    for combination in all_outfits:
        outfit = dict(zip(REQUIRED_SLOTS, combination))
        if is_valid_outfit(outfit):
            valid_outfits.append(outfit)

    if not valid_outfits:
        return None
    outfit = rng.choice(valid_outfits)
    if include_jacket:
        jackets = _candidates(closet, "jacket", mode, seasons=seasons)
        matching = [
            jacket
            for jacket in jackets
            if is_valid_outfit({**outfit, "jacket": jacket})
        ]
        if matching:
            outfit["jacket"] = rng.choice(matching)
    return outfit


def missing_slots(closet, mode, seasons=None):
    missing = []
    for slot in REQUIRED_SLOTS:
        candidates = _candidates(closet, slot, mode, seasons=seasons)
        if not candidates:
            missing.append(slot)
    return missing


def explain_no_outfit(closet, mode, seasons=None):
    missing = missing_slots(closet, mode, seasons=seasons)
    if missing:
        if seasons:
            season_text = " or ".join(seasons)
            return (
                f"No {mode} garments for {season_text} "
                f"for: {', '.join(missing)}."
            )
        return f"No {mode} garments for: {', '.join(missing)}."
    return f"Every {mode} combination clashes in color."


def format_outfit(outfit):
    lines = []
    for slot in REQUIRED_SLOTS:
        garment = outfit[slot]
        lines.append(f"{slot.capitalize()}: {garment.name} ({garment.color})")
    return "\n".join(lines)