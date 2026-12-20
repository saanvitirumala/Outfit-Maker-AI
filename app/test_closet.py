from closet import Closet, Garment


# Build the same four-garment closet used by the demo.
def make_closet():
    closet = Closet()
    closet.add(Garment("Blue denim jacket", "jacket", "blue", "fall"))
    closet.add(Garment("Black jeans", "bottom", "black", "fall"))
    closet.add(Garment("Red sneakers", "shoes", "red", "summer"))
    closet.add(Garment("Blue scarf", "accessory", "blue", "winter"))
    return closet


# Verify that color searches ignore capitalization.
def test_color_search_is_case_insensitive():
    closet = make_closet()
    results = closet.search(color="blue")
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