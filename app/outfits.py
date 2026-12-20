import itertools
import random


REQUIRED_SLOTS = ["top", "bottom", "shoes"]
NEUTRAL_COLORS = ["black", "white", "gray", "grey", "beige", "navy", "tan"]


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


def missing_slots(closet, mode):
    return [
        slot
        for slot in REQUIRED_SLOTS
        if not closet.search(category=slot, mode=mode)
    ]


def explain_no_outfit(closet, mode):
    empty_slots = missing_slots(closet, mode)
    if empty_slots:
        return f"Missing required slots: {', '.join(empty_slots)}"
    return "No valid outfit: every combination has a color clash"


def build_outfit(closet, mode, rng=random):
    candidate_lists = []
    for slot in REQUIRED_SLOTS:
        candidates = closet.search(category=slot, mode=mode)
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
    return rng.choice(valid_outfits)