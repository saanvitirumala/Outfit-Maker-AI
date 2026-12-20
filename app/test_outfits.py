from closet import Closet, Garment
from outfits import build_outfit


# Build a wardrobe with casual garments and a formal top decoy.
def make_wardrobe():
    closet = Closet()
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
    closet.add(
        Garment(
            "Black dress shirt",
            "top",
            "black",
            "all",
            modes=["formal"],
        )
    )
    return closet


# Verify that a casual outfit contains the expected top, bottom, and shoes.
def test_casual_outfit_has_top_bottom_shoes():
    outfit = build_outfit(make_wardrobe(), "casual")
    assert outfit["top"].name == "White tee"
    assert outfit["bottom"].name == "Blue jeans"
    assert outfit["shoes"].name == "White sneakers"