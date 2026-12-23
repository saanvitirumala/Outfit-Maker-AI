import pytest

from closet import (
    Closet,
    DEFAULT_MODES,
    Garment,
    clean_mode,
    find_new_modes,
    garment_from_data,
    parse_modes,
)


# Build the shared four-garment closet for tests.
def make_closet():
    closet = Closet()
    closet.add(
        Garment(
            "Blue denim jacket",
            "jacket",
            "blue",
            "fall",
            modes=["Casual"],
        )
    )
    closet.add(Garment("Black jeans", "bottom", "black", "fall"))
    closet.add(Garment("Red sneakers", "shoes", "red", "summer"))
    closet.add(
        Garment(
            "Blue scarf",
            "accessory",
            "blue",
            "winter",
            modes=["Casual", "School"],
        )
    )
    return closet


def test_garment_id_defaults_to_none():
    garment = Garment("T", "top", "white", "all")

    assert garment.id is None


def test_to_dict_does_not_include_id():
    garment = Garment("T", "top", "white", "all", garment_id=5)

    assert "id" not in garment.to_dict()


def test_garment_from_data_builds_cleaned_garment():
    garment = garment_from_data(
        {
            "name": "  White tee ",
            "category": "TOP",
            "color": "White",
            "season": "summer",
            "modes": ["Casual"],
        }
    )

    assert garment.name == "White tee"
    assert garment.category == "top"
    assert garment.color == "white"
    assert garment.modes == ["casual"]


def test_garment_from_data_requires_name():
    with pytest.raises(ValueError, match="name"):
        garment_from_data(
            {"category": "top", "color": "white", "season": "summer"}
        )


def test_garment_from_data_rejects_blank_color():
    with pytest.raises(ValueError):
        garment_from_data(
            {
                "name": "White tee",
                "category": "top",
                "color": "   ",
                "season": "summer",
            }
        )


def test_garment_from_data_rejects_unknown_category():
    with pytest.raises(ValueError, match="category"):
        garment_from_data(
            {
                "name": "Hat",
                "category": "hat",
                "color": "white",
                "season": "summer",
            }
        )


def test_garment_from_data_rejects_non_list_modes():
    with pytest.raises(ValueError, match="modes"):
        garment_from_data(
            {
                "name": "White tee",
                "category": "top",
                "color": "white",
                "season": "summer",
                "modes": "casual",
            }
        )


def test_garment_from_data_defaults_to_no_modes():
    garment = garment_from_data(
        {
            "name": "White tee",
            "category": "top",
            "color": "white",
            "season": "summer",
        }
    )

    assert garment.modes == []


def test_garment_from_data_rejects_non_dict():
    for data in (None, "not a dictionary"):
        with pytest.raises(ValueError):
            garment_from_data(data)


def test_garment_from_data_cleans_and_dedupes_modes():
    garment = garment_from_data(
        {
            "name": "White tee",
            "category": "top",
            "color": "white",
            "season": "summer",
            "modes": ["Casual", "casual", " "],
        }
    )

    assert garment.modes == ["casual"]


# Verify that color searches ignore capitalization.
def test_color_search_is_case_insensitive():
    closet = make_closet()
    results = closet.search(color="Blue")
    assert len(results) == 2


# Verify that both filters apply and the matching garment is returned.
def test_jacket_and_season_search_finds_blue_denim_jacket():
    closet = make_closet()
    results = closet.search(category="jacket", season="fall")
    assert len(results) == 1
    assert results[0].name == "Blue denim jacket"


# Verify that constructor normalization applies to categories.
def test_category_is_normalized_to_lowercase():
    garment = Garment("Test", "JACKET", "Blue", "Fall")
    assert garment.category == "jacket"


# Verify that dictionary conversion rebuilds every garment field.
def test_garment_round_trip_preserves_all_fields():
    garment = Garment("Test", "JACKET", "Blue", "Fall")
    rebuilt = Garment.from_dict(garment.to_dict())
    assert rebuilt.name == garment.name
    assert rebuilt.category == garment.category
    assert rebuilt.color == garment.color
    assert rebuilt.season == garment.season


# Verify that omitting filters returns every garment.
def test_search_without_filters_returns_all_garments():
    closet = make_closet()
    results = closet.search()
    assert len(results) == 4


# Verify that name searches match a substring.
def test_name_search_finds_denim_jacket():
    closet = make_closet()
    results = closet.search(name="denim")
    assert len(results) == 1
    assert results[0].name == "Blue denim jacket"


# Verify that saving and loading preserves the closet contents.
def test_closet_survives_save_and_load(tmp_path):
    path = tmp_path / "closet.json"
    original = make_closet()
    original.save(path)
    loaded = Closet.load(path)
    # Compare dictionary data so every field of every garment is checked.
    assert [g.to_dict() for g in loaded.garments] == [g.to_dict() for g in original.garments]


# Verify that loading a missing file gives an empty closet.
def test_load_missing_path_returns_empty_closet(tmp_path):
    loaded = Closet.load(tmp_path / "missing.json")
    assert loaded.garments == []


# Verify that garment modes are normalized to lowercase.
def test_garment_modes_are_normalized():
    garment = Garment("Test", "JACKET", "Blue", "Fall", modes=["Casual", "SCHOOL"])
    assert garment.modes == ["casual", "school"]


# Verify that dictionary conversion preserves garment modes.
def test_garment_round_trip_preserves_modes():
    garment = Garment("Test", "JACKET", "Blue", "Fall", modes=["Casual", "SCHOOL"])
    rebuilt = Garment.from_dict(garment.to_dict())
    assert rebuilt.modes == garment.modes


# Verify that old-style dictionary data defaults to no modes.
def test_from_dict_old_data_has_empty_modes():
    old_data = {
        "name": "Test",
        "category": "jacket",
        "color": "blue",
        "season": "fall",
    }
    garment = Garment.from_dict(old_data)
    assert garment.modes == []


# Verify that garments without modes do not share a mutable list.
def test_garments_without_modes_have_separate_lists():
    first = Garment("First", "JACKET", "Blue", "Fall")
    second = Garment("Second", "BOTTOM", "Black", "Fall")
    first.modes.append("gym")
    assert second.modes == []


# Verify that mode text is split, trimmed, and normalized.
def test_parse_modes_normalizes_valid_modes():
    assert parse_modes("casual, School") == ["casual", "school"]


# Verify that empty mode text produces no modes.
def test_parse_modes_empty_text_returns_empty_list():
    assert parse_modes("") == []


# Verify that repeated modes are returned only once.
def test_parse_modes_removes_repeated_modes():
    assert parse_modes("casual, casual") == ["casual"]


# Verify that one mode string is trimmed and normalized.
def test_clean_mode_normalizes_text():
    assert clean_mode("  School  ") == "school"


# Verify that inner whitespace is squeezed to one space.
def test_clean_mode_squeezes_inner_whitespace():
    assert clean_mode("  Date   Night ") == "date night"


# Verify that to_dict returns a copy of the modes list.
def test_to_dict_copies_modes_list():
    garment = Garment("Test", "JACKET", "Blue", "Fall", modes=["Casual"])
    data = garment.to_dict()
    data["modes"].append("school")
    assert garment.modes == ["casual"]


# Verify that new modes are returned once in their original order.
def test_find_new_modes_returns_unique_unknown_modes():
    assert find_new_modes(
        ["casual", "brunch", "brunch", "gym"],
        ["casual", "gym"],
    ) == ["brunch"]


# Verify that known modes include defaults and custom garment modes.
def test_known_modes_includes_defaults_and_custom_modes():
    closet = Closet()
    closet.add(Garment("Test", "JACKET", "Blue", "Fall", modes=["Brunch"]))
    assert closet.known_modes() == DEFAULT_MODES + ["brunch"]


# Verify that mode search matches a garment's mode list.
def test_mode_search_finds_matching_garment():
    closet = Closet()
    closet.add(Garment("Test", "JACKET", "Blue", "Fall", modes=["Brunch"]))
    results = closet.search(mode="BRUNCH")
    assert len(results) == 1
    assert results[0].name == "Test"


# Verify that casual mode search finds both casual garments.
def test_casual_mode_search_finds_two_garments():
    closet = make_closet()
    results = closet.search(mode="casual")
    assert len(results) == 2