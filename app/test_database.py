from closet import Closet, Garment
from database import (
    add_garment,
    all_garments,
    delete_garment,
    import_json_closet,
    init_db,
    load_closet,
    update_garment,
)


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


def test_all_garments_sets_ids(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)
    add_garment(path, Garment("White tee", "top", "white", "summer"))
    add_garment(path, Garment("Blue jeans", "bottom", "blue", "all"))

    assert [garment.id for garment in all_garments(path)] == [1, 2]


def test_delete_garment_removes_it_and_returns_true(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)
    add_garment(path, Garment("White tee", "top", "white", "summer"))
    add_garment(path, Garment("Blue jeans", "bottom", "blue", "all"))

    deleted = delete_garment(path, 1)

    assert deleted is True
    remaining = all_garments(path)
    assert len(remaining) == 1
    assert remaining[0].name == "Blue jeans"


def test_delete_missing_garment_returns_false(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)

    assert delete_garment(path, 1) is False


def test_update_garment_replaces_fields(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)
    add_garment(path, Garment("White tee", "top", "white", "summer"))
    add_garment(path, Garment("Blue jeans", "bottom", "blue", "all"))
    replacement = Garment(
        "Black shirt",
        "top",
        "black",
        "winter",
        modes=["formal"],
    )

    updated = update_garment(path, 1, replacement)

    assert updated is True
    garments = all_garments(path)
    assert garments[0].id == 1
    assert garments[0].to_dict() == replacement.to_dict()
    assert garments[1].id == 2
    assert garments[1].to_dict() == Garment(
        "Blue jeans", "bottom", "blue", "all"
    ).to_dict()


def test_update_missing_garment_returns_false(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)

    assert update_garment(
        path,
        1,
        Garment("White tee", "top", "white", "summer"),
    ) is False


def test_deleted_id_is_not_reused(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)
    first_id = add_garment(path, Garment("White tee", "top", "white", "summer"))
    delete_garment(path, first_id)

    next_id = add_garment(path, Garment("Blue jeans", "bottom", "blue", "all"))

    assert next_id == 2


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


def test_load_closet_on_new_path_is_empty(tmp_path):
    closet = load_closet(tmp_path / "new.db")

    assert closet.garments == []


def test_load_closet_returns_stored_garments(tmp_path):
    path = tmp_path / "test.db"
    first = Garment("White tee", "top", "white", "summer")
    second = Garment("Blue jeans", "bottom", "blue", "all")
    init_db(path)
    add_garment(path, first)
    add_garment(path, second)

    closet = load_closet(path)

    assert [garment.to_dict() for garment in closet.garments] == [
        first.to_dict(),
        second.to_dict(),
    ]


def test_import_json_closet_copies_garments(tmp_path):
    json_path = tmp_path / "closet.json"
    db_path = tmp_path / "test.db"
    original = Closet()
    original.add(Garment("White tee", "top", "white", "summer"))
    original.add(Garment("Blue jeans", "bottom", "blue", "all"))
    original.save(json_path)

    imported = import_json_closet(json_path, db_path)

    assert imported == 2
    assert [
        garment.to_dict() for garment in load_closet(db_path).garments
    ] == [garment.to_dict() for garment in original.garments]


def test_import_runs_only_once(tmp_path):
    json_path = tmp_path / "closet.json"
    db_path = tmp_path / "test.db"
    original = Closet()
    original.add(Garment("White tee", "top", "white", "summer"))
    original.add(Garment("Blue jeans", "bottom", "blue", "all"))
    original.save(json_path)
    import_json_closet(json_path, db_path)

    imported = import_json_closet(json_path, db_path)

    assert imported == 0
    assert len(load_closet(db_path).garments) == 2


def test_import_missing_json_returns_zero(tmp_path):
    imported = import_json_closet(
        tmp_path / "missing.json",
        tmp_path / "test.db",
    )

    assert imported == 0