import web

from closet import Garment
from database import add_garment, all_garments, init_db
from weather import WeatherError
from web import app


def make_database(tmp_path, monkeypatch, garments):
    path = tmp_path / "test.db"
    init_db(path)
    for garment in garments:
        add_garment(path, garment)
    monkeypatch.setattr(web, "DATABASE_PATH", path)


def test_home_page_loads():
    client = app.test_client()
    response = client.get("/")

    assert response.status_code == 200
    assert b"Outfit Maker" in response.data


def test_health_returns_ok_json():
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_closet_page_lists_garments(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    init_db(path)
    add_garment(path, Garment("White tee", "top", "white", "summer"))
    monkeypatch.setattr(web, "DATABASE_PATH", path)

    response = app.test_client().get("/closet")

    assert response.status_code == 200
    assert b"White tee" in response.data


def test_closet_page_shows_empty_message(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATABASE_PATH", tmp_path / "missing.db")

    response = app.test_client().get("/closet")

    assert b"Your closet is empty." in response.data


def test_closet_page_escapes_html(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    init_db(path)
    add_garment(path, Garment("<b>Bold</b>", "top", "white", "summer"))
    monkeypatch.setattr(web, "DATABASE_PATH", path)

    response = app.test_client().get("/closet")

    assert b"&lt;b&gt;" in response.data
    assert b"<b>Bold</b>" not in response.data


def test_api_garments_returns_all(tmp_path, monkeypatch):
    first = Garment("White tee", "top", "white", "summer", modes=["casual"])
    second = Garment("Blue jeans", "bottom", "blue", "all")
    make_database(tmp_path, monkeypatch, [first, second])

    response = app.test_client().get("/api/garments")

    assert response.status_code == 200
    assert response.get_json() == {
        "garments": [
            {"id": 1, **first.to_dict()},
            {"id": 2, **second.to_dict()},
        ]
    }


def test_api_garments_empty_returns_empty_list(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])

    response = app.test_client().get("/api/garments")

    assert response.get_json() == {"garments": []}


def test_api_garments_filters_by_category(tmp_path, monkeypatch):
    top = Garment("White tee", "top", "white", "summer")
    bottom = Garment("Blue jeans", "bottom", "blue", "all")
    make_database(tmp_path, monkeypatch, [top, bottom])

    response = app.test_client().get("/api/garments?category=top")
    data = response.get_json()

    assert len(data["garments"]) == 1
    assert data["garments"][0]["name"] == top.name


def test_api_garments_combines_filters(tmp_path, monkeypatch):
    match = Garment("Casual white tee", "top", "white", "summer", modes=["casual"])
    garments = [
        match,
        Garment("Formal white tee", "top", "white", "summer", modes=["casual"]),
        Garment("Casual white tee", "bottom", "white", "summer", modes=["casual"]),
        Garment("Casual white tee", "top", "red", "summer", modes=["casual"]),
        Garment("Casual white tee", "top", "white", "winter", modes=["casual"]),
        Garment("Casual white tee", "top", "white", "summer", modes=["formal"]),
    ]
    make_database(tmp_path, monkeypatch, garments)

    response = app.test_client().get(
        "/api/garments?"
        "name=%20Casual%20white%20tee%20&category=%20top%20&color=%20white%20"
        "&season=%20summer%20&mode=%20casual%20"
    )

    assert response.get_json()["garments"] == [
        {"id": 1, **match.to_dict()}
    ]


def test_api_garments_ignores_empty_filter(tmp_path, monkeypatch):
    first = Garment("White tee", "top", "white", "summer")
    second = Garment("Blue jeans", "bottom", "blue", "all")
    make_database(tmp_path, monkeypatch, [first, second])

    response = app.test_client().get("/api/garments?color=")

    assert response.get_json() == {
        "garments": [
            {"id": 1, **first.to_dict()},
            {"id": 2, **second.to_dict()},
        ]
    }


def test_api_modes_includes_defaults_and_custom(tmp_path, monkeypatch):
    garment = Garment("Brunch dress", "top", "pink", "summer", modes=["brunch"])
    make_database(tmp_path, monkeypatch, [garment])

    response = app.test_client().get("/api/modes")
    modes = response.get_json()["modes"]

    assert "casual" in modes
    assert "brunch" in modes


def test_api_post_creates_garment(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    body = {
        "name": "  White tee ",
        "category": "TOP",
        "color": "White",
        "season": "summer",
        "modes": ["Casual"],
    }

    response = app.test_client().post("/api/garments", json=body)
    garment = response.get_json()["garment"]

    assert response.status_code == 201
    assert garment == {
        "id": 1,
        "name": "White tee",
        "category": "top",
        "color": "white",
        "season": "summer",
        "modes": ["casual"],
    }


def test_api_post_saves_to_database_and_returns_id(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    body = {
        "name": "White tee",
        "category": "top",
        "color": "white",
        "season": "summer",
    }

    response = app.test_client().post("/api/garments", json=body)

    assert len(all_garments(tmp_path / "test.db")) == 1
    assert response.get_json()["id"] == 1


def test_api_post_invalid_category_returns_400(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    body = {
        "name": "Hat",
        "category": "hat",
        "color": "white",
        "season": "summer",
    }

    response = app.test_client().post("/api/garments", json=body)

    assert response.status_code == 400
    assert "category" in response.get_json()["error"]
    assert all_garments(tmp_path / "test.db") == []


def test_api_post_without_body_returns_400(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])

    response = app.test_client().post("/api/garments")

    assert response.status_code == 400


def test_api_post_malformed_json_returns_400(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])

    response = app.test_client().post(
        "/api/garments",
        data="{bad",
        content_type="application/json",
    )

    assert response.status_code == 400


def test_api_post_then_get_includes_new_garment(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    body = {
        "name": "White tee",
        "category": "top",
        "color": "white",
        "season": "summer",
    }
    client = app.test_client()

    client.post("/api/garments", json=body)
    response = client.get("/api/garments")

    assert response.get_json()["garments"][0]["name"] == "White tee"


def test_api_delete_removes_garment(tmp_path, monkeypatch):
    first = Garment("White tee", "top", "white", "summer")
    make_database(tmp_path, monkeypatch, [first])

    response = app.test_client().delete("/api/garments/1")

    assert response.status_code == 200
    assert response.get_json() == {"deleted": 1}
    assert all_garments(tmp_path / "test.db") == []


def test_api_delete_missing_returns_404(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])

    response = app.test_client().delete("/api/garments/1")

    assert response.status_code == 404
    assert response.get_json()["error"]


def test_api_put_updates_garment(tmp_path, monkeypatch):
    original = Garment("White tee", "top", "white", "summer")
    make_database(tmp_path, monkeypatch, [original])
    body = {
        "name": "  Black shirt ",
        "category": "TOP",
        "color": "Black",
        "season": "winter",
        "modes": ["Formal"],
    }
    updated_garment = Garment(
        "Black shirt",
        "top",
        "black",
        "winter",
        modes=["formal"],
    )

    response = app.test_client().put("/api/garments/1", json=body)
    expected = {"id": 1, **updated_garment.to_dict()}

    assert response.status_code == 200
    assert response.get_json()["garment"] == expected
    updated = all_garments(tmp_path / "test.db")
    assert len(updated) == 1
    assert updated[0].id == 1
    assert updated[0].to_dict() == updated_garment.to_dict()


def test_api_put_invalid_returns_400(tmp_path, monkeypatch):
    original = Garment("White tee", "top", "white", "summer")
    make_database(tmp_path, monkeypatch, [original])
    body = {
        "name": "Hat",
        "category": "hat",
        "color": "black",
        "season": "winter",
    }

    response = app.test_client().put("/api/garments/1", json=body)

    assert response.status_code == 400
    assert all_garments(tmp_path / "test.db")[0].to_dict() == original.to_dict()


def test_api_put_missing_returns_404(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    body = {
        "name": "Black shirt",
        "category": "top",
        "color": "black",
        "season": "winter",
    }

    response = app.test_client().put("/api/garments/1", json=body)

    assert response.status_code == 404
    assert response.get_json()["error"]


def test_api_outfit_returns_outfit(tmp_path, monkeypatch):
    top = Garment("White tee", "top", "white", "summer", modes=["casual"])
    bottom = Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"])
    shoes = Garment("White sneakers", "shoes", "white", "summer", modes=["casual"])
    make_database(tmp_path, monkeypatch, [top, bottom, shoes])

    response = app.test_client().get("/api/outfit?mode=casual")

    assert response.status_code == 200
    data = response.get_json()
    assert data["outfit"] == {
        "top": {"id": 1, **top.to_dict()},
        "bottom": {"id": 2, **bottom.to_dict()},
        "shoes": {"id": 3, **shoes.to_dict()},
    }
    assert data["reason"] is None


def test_api_outfit_no_outfit_returns_reason(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)

    response = app.test_client().get("/api/outfit?mode=formal")

    assert response.status_code == 200
    data = response.get_json()
    assert data["outfit"] is None
    assert data["reason"]
    assert "formal" in data["reason"]


def test_api_outfit_requires_mode(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])

    response = app.test_client().get("/api/outfit")

    assert response.status_code == 400
    assert response.get_json()["error"]


def test_api_outfit_cleans_mode_text(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)

    response = app.test_client().get("/api/outfit?mode=CASUAL")

    assert response.status_code == 200
    assert response.get_json()["outfit"] is not None


def test_api_today_returns_weather_seasons_and_jacket(tmp_path, monkeypatch):
    top = Garment("Gray sweater", "top", "gray", "fall", modes=["casual"])
    bottom = Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"])
    shoes = Garment("Black boots", "shoes", "black", "any", modes=["casual"])
    jacket = Garment("Black jacket", "jacket", "black", "fall", modes=["casual"])
    make_database(tmp_path, monkeypatch, [top, bottom, shoes, jacket])
    fake_weather = {"temp_f": 58.2, "raining": False, "location": "Albany, NY"}
    monkeypatch.setattr(web, "get_weather", lambda: fake_weather)

    response = app.test_client().get("/api/today?mode=casual")

    assert response.status_code == 200
    assert response.get_json() == {
        "weather": fake_weather,
        "seasons": ["fall", "spring"],
        "outfit": {
            "top": {"id": 1, **top.to_dict()},
            "bottom": {"id": 2, **bottom.to_dict()},
            "shoes": {"id": 3, **shoes.to_dict()},
            "jacket": {"id": 4, **jacket.to_dict()},
        },
        "reason": None,
        "weather_error": None,
    }


def test_api_today_omits_jacket_when_warm(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
        Garment("Black jacket", "jacket", "black", "all", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)
    monkeypatch.setattr(
        web,
        "get_weather",
        lambda: {"temp_f": 75.0, "raining": False, "location": "Albany, NY"},
    )

    response = app.test_client().get("/api/today?mode=casual")
    data = response.get_json()

    assert response.status_code == 200
    assert data["seasons"] == ["summer"]
    assert "jacket" not in data["outfit"]


def test_api_today_weather_failure_falls_back_without_weather(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)

    def fail_weather():
        raise WeatherError("Weather service unavailable.")

    monkeypatch.setattr(web, "get_weather", fail_weather)

    response = app.test_client().get("/api/today?mode=casual")
    data = response.get_json()

    assert response.status_code == 200
    assert data["weather"] is None
    assert data["seasons"] is None
    assert data["weather_error"] == "Weather service unavailable."
    assert data["outfit"] is not None
    assert "jacket" not in data["outfit"]
    assert data["reason"] is None


def test_api_today_no_matching_outfit_returns_reason(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)
    fake_weather = {"temp_f": 30.0, "raining": True, "location": "Albany, NY"}
    monkeypatch.setattr(web, "get_weather", lambda: fake_weather)

    response = app.test_client().get("/api/today?mode=casual")
    data = response.get_json()

    assert response.status_code == 200
    assert data["weather"] == fake_weather
    assert data["seasons"] == ["winter"]
    assert data["outfit"] is None
    assert "winter" in data["reason"]
    assert data["weather_error"] is None


def test_api_today_requires_mode(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])

    response = app.test_client().get("/api/today")

    assert response.status_code == 400
    assert response.get_json()["error"]