import random

from closet import Closet, Garment
from outfits import (
    build_outfit,
    colors_clash,
    explain_no_outfit,
    format_outfit,
    is_valid_outfit,
    matches_season,
    missing_slots,
    seasons_for_temp,
)


# Build a wardrobe with casual garments and a formal top decoy.
def make_wardrobe():
    closet = Closet()
    closet.add(
        Garment(
            "Black dress shirt",
            "top",
            "black",
            "all",
            modes=["formal"],
        )
    )
    closet.add(
        Garment(
            "White tee",
            "top",
            "white",
            "summer",
            modes=["casual"],
        )
    )
    closet.add(
        Garment(
            "Blue jeans",
            "bottom",
            "blue",
            "all",
            modes=["casual"],
        )
    )
    closet.add(
        Garment(
            "White sneakers",
            "shoes",
            "white",
            "summer",
            modes=["casual"],
        )
    )
    return closet


def make_two_top_wardrobe():
    closet = Closet()
    closet.add(
        Garment(
            "Blue jeans",
            "bottom",
            "blue",
            "all",
            modes=["casual"],
        )
    )
    closet.add(
        Garment(
            "White sneakers",
            "shoes",
            "white",
            "summer",
            modes=["casual"],
        )
    )
    closet.add(
        Garment(
            "White tee",
            "top",
            "white",
            "summer",
            modes=["casual"],
        )
    )
    closet.add(
        Garment(
            "Gray tee",
            "top",
            "gray",
            "all",
            modes=["casual"],
        )
    )
    return closet


# Verify that a casual outfit contains the expected top, bottom, and shoes.
def test_casual_outfit_has_top_bottom_shoes():
    outfit = build_outfit(make_wardrobe(), "casual")
    assert outfit["top"].name == "White tee"
    assert outfit["bottom"].name == "Blue jeans"
    assert outfit["shoes"].name == "White sneakers"


def test_formal_top_is_not_used_in_casual_outfit():
    outfit = build_outfit(make_wardrobe(), "casual")
    assert outfit["top"].name != "Black dress shirt"


def test_missing_slot_returns_none():
    assert build_outfit(make_wardrobe(), "formal") is None


def test_same_seed_gives_same_outfit():
    wardrobe = make_two_top_wardrobe()
    first = build_outfit(wardrobe, "casual", rng=random.Random(42))
    second = build_outfit(wardrobe, "casual", rng=random.Random(42))

    assert first["top"].name == second["top"].name


def test_both_tops_can_be_chosen():
    wardrobe = make_two_top_wardrobe()
    top_names = set()

    for _ in range(30):
        outfit = build_outfit(wardrobe, "casual")
        top_names.add(outfit["top"].name)

    assert top_names == {"White tee", "Gray tee"}


def test_different_bright_colors_clash():
    red = Garment("Red tee", "top", "red", "all")
    green = Garment("Green jeans", "bottom", "green", "all")

    assert colors_clash(red, green)


def test_neutral_and_matching_colors_do_not_clash():
    red = Garment("Red tee", "top", "red", "all")
    black = Garment("Black shirt", "top", "black", "all")
    white = Garment("White sneakers", "shoes", "white", "all")

    assert not colors_clash(red, black)
    assert not colors_clash(black, white)
    assert not colors_clash(red, red)


def test_off_white_is_neutral():
    top = Garment("Off-white top", "top", "off-white", "all")
    bottom = Garment("Pink pants", "bottom", "pink", "all")

    assert not colors_clash(top, bottom)


def test_outfit_with_clashing_pair_is_invalid():
    outfit = {
        "top": Garment("Red tee", "top", "red", "all"),
        "bottom": Garment("Green jeans", "bottom", "green", "all"),
        "shoes": Garment("White sneakers", "shoes", "white", "all"),
    }

    assert not is_valid_outfit(outfit)


def test_build_outfit_avoids_clashing_colors():
    closet = Closet()
    closet.add(Garment("Red tee", "top", "red", "all", modes=["casual"]))
    closet.add(Garment("White tee", "top", "white", "all", modes=["casual"]))
    closet.add(Garment("Green jeans", "bottom", "green", "all", modes=["casual"]))
    closet.add(
        Garment("White sneakers", "shoes", "white", "all", modes=["casual"])
    )

    for _ in range(20):
        outfit = build_outfit(closet, "casual")
        assert outfit["top"].name == "White tee"


def test_build_outfit_returns_none_when_every_combination_clashes():
    closet = Closet()
    closet.add(Garment("Red tee", "top", "red", "all", modes=["casual"]))
    closet.add(Garment("Green jeans", "bottom", "green", "all", modes=["casual"]))
    closet.add(
        Garment("Black sneakers", "shoes", "black", "all", modes=["casual"])
    )

    assert build_outfit(closet, "casual") is None


def test_missing_slots_lists_empty_slots():
    assert missing_slots(make_wardrobe(), "formal") == ["bottom", "shoes"]


def test_missing_slots_empty_when_outfit_possible():
    assert missing_slots(make_wardrobe(), "casual") == []


def test_explain_names_missing_slots():
    explanation = explain_no_outfit(make_wardrobe(), "formal")

    assert "shoes" in explanation


def test_explain_mentions_clash():
    closet = Closet()
    closet.add(Garment("Red tee", "top", "red", "all", modes=["casual"]))
    closet.add(Garment("Green jeans", "bottom", "green", "all", modes=["casual"]))
    closet.add(
        Garment("Black sneakers", "shoes", "black", "all", modes=["casual"])
    )

    explanation = explain_no_outfit(closet, "casual")

    assert "clash" in explanation


def test_format_outfit_lists_each_slot():
    outfit = {
        "top": Garment("White tee", "top", "white", "all"),
        "bottom": Garment("Blue jeans", "bottom", "blue", "all"),
        "shoes": Garment("White sneakers", "shoes", "white", "all"),
    }

    assert format_outfit(outfit) == (
        "Top: White tee (white)\n"
        "Bottom: Blue jeans (blue)\n"
        "Shoes: White sneakers (white)"
    )


def test_seasons_for_temp_boundaries():
    assert seasons_for_temp(44.9) == ["winter"]
    assert seasons_for_temp(45) == ["fall", "spring"]
    assert seasons_for_temp(69.9) == ["fall", "spring"]
    assert seasons_for_temp(70) == ["summer"]


def test_matches_season_respects_all_and_any():
    summer = Garment("White tee", "top", "white", "summer")
    all_season = Garment("Blue jeans", "bottom", "blue", "all")
    any_season = Garment("Black shoes", "shoes", "black", "any")

    assert matches_season(summer, ["summer"])
    assert not matches_season(summer, ["winter"])
    assert matches_season(all_season, ["winter"])
    assert matches_season(any_season, ["fall", "spring"])


def test_build_outfit_filters_by_season_and_keeps_all_and_any():
    closet = Closet()
    closet.add(Garment("Tank top", "top", "white", "summer", modes=["casual"]))
    closet.add(Garment("Wool sweater", "top", "gray", "winter", modes=["casual"]))
    closet.add(Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]))
    closet.add(Garment("Black boots", "shoes", "black", "any", modes=["casual"]))

    outfit = build_outfit(closet, "casual", seasons=seasons_for_temp(32))

    assert outfit["top"].name == "Wool sweater"
    assert outfit["bottom"].name == "Blue jeans"
    assert outfit["shoes"].name == "Black boots"


def test_build_outfit_returns_none_when_no_garment_matches_season():
    assert build_outfit(make_wardrobe(), "casual", seasons=["winter"]) is None


def test_explain_no_outfit_mentions_seasons_when_filtered():
    explanation = explain_no_outfit(
        make_wardrobe(), "casual", seasons=["fall", "spring"]
    )

    assert "fall or spring" in explanation
    assert "top" in explanation
    assert "shoes" in explanation


def test_build_outfit_adds_matching_jacket_when_requested():
    closet = make_wardrobe()
    closet.add(
        Garment("Black denim jacket", "jacket", "black", "fall", modes=["casual"])
    )

    outfit = build_outfit(
        closet, "casual", seasons=["fall", "spring", "summer"], include_jacket=True
    )

    assert outfit["jacket"].name == "Black denim jacket"


def test_build_outfit_without_jacket_is_not_blocked():
    outfit = build_outfit(make_wardrobe(), "casual", include_jacket=True)

    assert "top" in outfit
    assert "bottom" in outfit
    assert "shoes" in outfit
    assert "jacket" not in outfit


def test_build_outfit_skips_jacket_that_clashes_with_outfit():
    closet = Closet()
    closet.add(Garment("Red tee", "top", "red", "all", modes=["casual"]))
    closet.add(Garment("Red jeans", "bottom", "red", "all", modes=["casual"]))
    closet.add(Garment("Black shoes", "shoes", "black", "all", modes=["casual"]))
    closet.add(Garment("Green jacket", "jacket", "green", "all", modes=["casual"]))

    outfit = build_outfit(closet, "casual", include_jacket=True)

    assert outfit is not None
    assert "jacket" not in outfit


def test_build_outfit_omits_jacket_by_default():
    closet = make_wardrobe()
    closet.add(
        Garment("Black denim jacket", "jacket", "black", "all", modes=["casual"])
    )

    outfit = build_outfit(closet, "casual")

    assert "jacket" not in outfit


def test_build_outfit_skips_jacket_from_wrong_season():
    closet = Closet()
    closet.add(Garment("White tee", "top", "white", "all", modes=["casual"]))
    closet.add(Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]))
    closet.add(Garment("Black boots", "shoes", "black", "all", modes=["casual"]))
    closet.add(Garment("Heavy parka", "jacket", "black", "winter", modes=["casual"]))

    outfit = build_outfit(
        closet,
        "casual",
        seasons=seasons_for_temp(58),
        include_jacket=True,
    )

    assert outfit is not None
    assert "jacket" not in outfit