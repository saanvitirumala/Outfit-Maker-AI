from closet import Garment
from database import add_garment, all_garments, init_db


def test_new_database_has_no_garments(tmp_path):
    path = tmp_path / "test.db"

    init_db(path)

    assert all_garments(path) == []


def test_add_garment_returns_id_and_saves(tmp_path):
    path = tmp_path / "test.db"
    original = Garment("White tee", "top", "white", "summer")
    init_db(path)

    garment_id = add_garment(path, original)

    assert garment_id == 1
    garments = all_garments(path)
    assert len(garments) == 1
    assert garments[0].to_dict() == original.to_dict()


def test_modes_survive_storage(tmp_path):
    path = tmp_path / "test.db"
    original = Garment(
        "Blue jeans",
        "bottom",
        "blue",
        "all",
        modes=["casual", "date night"],
    )
    init_db(path)
    add_garment(path, original)

    assert all_garments(path)[0].modes == ["casual", "date night"]


def test_init_db_twice_keeps_data(tmp_path):
    path = tmp_path / "test.db"
    original = Garment("White tee", "top", "white", "summer")
    init_db(path)
    add_garment(path, original)

    init_db(path)

    assert all_garments(path)[0].to_dict() == original.to_dict()


def test_garments_keep_insert_order(tmp_path):
    path = tmp_path / "test.db"
    first = Garment("White tee", "top", "white", "summer")
    second = Garment("Blue jeans", "bottom", "blue", "all")
    init_db(path)
    add_garment(path, first)
    add_garment(path, second)

    garments = all_garments(path)

    assert [garment.to_dict() for garment in garments] == [
        first.to_dict(),
        second.to_dict(),
    ]


def test_special_characters_are_stored_safely(tmp_path):
    path = tmp_path / "test.db"
    original = Garment(
        "Robert'); DROP TABLE garments;--",
        "top",
        "white",
        "summer",
    )
    init_db(path)
    add_garment(path, original)

    assert all_garments(path)[0].name == "Robert'); DROP TABLE garments;--"
    assert all_garments(path)[0].to_dict() == original.to_dict()

    add_garment(path, Garment("Black jeans", "bottom", "black", "all"))

    assert len(all_garments(path)) == 2