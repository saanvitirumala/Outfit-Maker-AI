import io
import sqlite3
from pathlib import Path

import pytest

import auth
import web

from closet import Garment
from database import add_garment, all_garments, init_db
from tagger import TaggerError
from weather import WeatherError
from web import app


PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16


class AuthTestClient:
    """Thin wrapper that sends the session CSRF token on mutating requests."""

    def __init__(self, client, csrf_token):
        self._client = client
        self._csrf = csrf_token

    def _with_csrf(self, kwargs):
        headers = dict(kwargs.pop("headers", {}) or {})
        headers.setdefault("X-CSRF-Token", self._csrf)
        kwargs["headers"] = headers
        return kwargs

    def get(self, *args, **kwargs):
        return self._client.get(*args, **kwargs)

    def post(self, *args, **kwargs):
        return self._client.post(*args, **self._with_csrf(kwargs))

    def put(self, *args, **kwargs):
        return self._client.put(*args, **self._with_csrf(kwargs))

    def delete(self, *args, **kwargs):
        return self._client.delete(*args, **self._with_csrf(kwargs))


@pytest.fixture(autouse=True)
def signed_in_client(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "test-password")
    monkeypatch.delenv("PRODUCTION", raising=False)
    monkeypatch.delenv("PYTHONANYWHERE_DOMAIN", raising=False)

    orig_test_client = app.test_client

    def make_authed_client(*args, **kwargs):
        client = orig_test_client(*args, **kwargs)
        with client.session_transaction() as sess:
            sess["authenticated"] = True
            token = auth.ensure_csrf_token(sess)
        return AuthTestClient(client, token)

    monkeypatch.setattr(app, "test_client", make_authed_client)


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
    monkeypatch.setattr(web, "get_weather", lambda **_kwargs: fake_weather)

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
        lambda **_kwargs: {"temp_f": 75.0, "raining": False, "location": "Albany, NY"},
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

    def fail_weather(**_kwargs):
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
    monkeypatch.setattr(web, "get_weather", lambda **_kwargs: fake_weather)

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


def test_api_today_accepts_custom_location_and_validates_coords(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)
    seen = {}

    def fake_weather(location=None, latitude=None, longitude=None):
        seen["location"] = location
        seen["latitude"] = latitude
        seen["longitude"] = longitude
        return {"temp_f": 72.0, "raining": False, "location": location}

    monkeypatch.setattr(web, "get_weather", fake_weather)
    client = app.test_client()

    res = client.get("/api/today?mode=casual&lat=42.3584&lon=-71.0598&location=Boston,%20MA")
    assert res.status_code == 200
    assert seen == {
        "location": "Boston, MA",
        "latitude": 42.3584,
        "longitude": -71.0598,
    }
    assert res.get_json()["weather"]["location"] == "Boston, MA"

    # Reject incomplete or out-of-range coordinates
    assert client.get("/api/today?mode=casual&lat=42.35").status_code == 400
    assert client.get("/api/today?mode=casual&lat=999&lon=-71").status_code == 400


def test_api_geocode_searches_and_validates_query(monkeypatch):
    monkeypatch.setattr(
        web,
        "search_cities",
        lambda q: [
            {
                "name": q,
                "region": "Massachusetts",
                "country": "United States",
                "label": f"{q}, Massachusetts, United States",
                "lat": 42.3584,
                "lon": -71.0598,
            }
        ],
    )
    client = app.test_client()

    assert client.get("/api/geocode").status_code == 400
    res = client.get("/api/geocode?q=Boston")
    assert res.status_code == 200
    assert res.get_json()["results"][0]["label"] == "Boston, Massachusetts, United States"


def test_legacy_database_migrates_photo_column(tmp_path, monkeypatch):
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE garments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            color TEXT NOT NULL,
            season TEXT NOT NULL,
            modes TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "INSERT INTO garments (name, category, color, season, modes) VALUES (?, ?, ?, ?, ?)",
        ("Legacy tee", "top", "white", "summer", '["casual"]'),
    )
    conn.commit()
    conn.close()
    monkeypatch.setattr(web, "DATABASE_PATH", path)

    response = app.test_client().get("/api/garments")
    assert response.status_code == 200
    assert response.get_json()["garments"][0]["name"] == "Legacy tee"


def test_photo_upload_serve_replace_and_delete(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    make_database(tmp_path, monkeypatch, [Garment("White tee", "top", "white", "summer")])
    monkeypatch.setattr(web, "UPLOAD_DIR", upload_dir)
    client = app.test_client()

    # Upload first photo
    upload = client.post(
        "/api/garments/1/photo",
        data={"photo": (io.BytesIO(PNG_BYTES), "shirt.png")},
        content_type="multipart/form-data",
    )
    assert upload.status_code == 200
    first_url = upload.get_json()["photo_url"]
    assert first_url.startswith("/uploads/")
    first_name = first_url.rsplit("/", 1)[1]
    assert (upload_dir / first_name).is_file()

    # Serve uploaded photo
    with client.get(first_url) as served:
        assert served.status_code == 200
        assert served.data == PNG_BYTES

    # Updating text fields keeps the uploaded photo
    put_res = client.put(
        "/api/garments/1",
        json={
            "name": "Cream tee",
            "category": "top",
            "color": "cream",
            "season": "summer",
            "modes": ["casual"],
        },
    )
    assert put_res.get_json()["garment"]["photo_url"] == first_url

    # Delete photo endpoint removes file and clears URL
    del_photo = client.delete("/api/garments/1/photo")
    assert del_photo.status_code == 200
    assert "photo_url" not in del_photo.get_json()["garment"]
    assert not (upload_dir / first_name).exists()


def test_photo_upload_rejects_fake_image_and_traversal(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [Garment("White tee", "top", "white", "summer")])
    monkeypatch.setattr(web, "UPLOAD_DIR", tmp_path / "uploads")
    client = app.test_client()

    bad = client.post(
        "/api/garments/1/photo",
        data={"photo": (io.BytesIO(b"not an image"), "fake.jpg")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400
    assert "JPEG, PNG, GIF, or WebP" in bad.get_json()["error"]

    traversal = client.get("/uploads/..%2Fweb.py")
    assert traversal.status_code == 404


def test_delete_garment_deletes_photo_file(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    make_database(tmp_path, monkeypatch, [Garment("White tee", "top", "white", "summer")])
    monkeypatch.setattr(web, "UPLOAD_DIR", upload_dir)
    client = app.test_client()

    upload = client.post(
        "/api/garments/1/photo",
        data={"photo": (io.BytesIO(PNG_BYTES), "shirt.png")},
        content_type="multipart/form-data",
    )
    filename = upload.get_json()["photo_url"].rsplit("/", 1)[1]
    assert (upload_dir / filename).is_file()

    assert client.delete("/api/garments/1").status_code == 200
    assert not (upload_dir / filename).exists()


def test_favorites_save_list_remove_and_handle_deleted_garment(tmp_path, monkeypatch):
    garments = [
        Garment("White tee", "top", "white", "summer", modes=["casual"]),
        Garment("Blue jeans", "bottom", "blue", "all", modes=["casual"]),
        Garment("White sneakers", "shoes", "white", "summer", modes=["casual"]),
    ]
    make_database(tmp_path, monkeypatch, garments)
    client = app.test_client()

    created = client.post(
        "/api/favorites",
        json={"mode": "Casual", "outfit": {"top": 1, "bottom": 2, "shoes": 3}},
    )
    assert created.status_code == 201
    fav_id = created.get_json()["id"]

    # Delete one garment used by the favorite
    assert client.delete("/api/garments/2").status_code == 200

    listing = client.get("/api/favorites")
    assert listing.status_code == 200
    items = listing.get_json()["favorites"][0]["items"]
    by_slot = {item["slot"]: item for item in items}
    assert by_slot["top"]["missing"] is False
    assert by_slot["top"]["garment"]["name"] == "White tee"
    assert by_slot["bottom"]["missing"] is True
    assert by_slot["bottom"]["garment"] is None

    assert client.delete(f"/api/favorites/{fav_id}").status_code == 200
    assert client.get("/api/favorites").get_json()["favorites"] == []


def test_favorites_validation_and_404(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    client = app.test_client()

    assert client.post("/api/favorites", json={"outfit": {"top": 1}}).status_code == 400
    assert client.post("/api/favorites", json={"mode": "casual", "outfit": {}}).status_code == 400
    assert client.delete("/api/favorites/99").status_code == 404


def test_api_scan_returns_suggestion_without_saving(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    monkeypatch.setattr(
        web,
        "scan_garment",
        lambda _data, _mime: {
            "name": "White crew tee",
            "category": "top",
            "color": "white",
            "season": "summer",
            "modes": ["casual"],
        },
    )
    client = app.test_client()

    res = client.post(
        "/api/scan",
        data={"photo": (io.BytesIO(PNG_BYTES), "tee.png")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    assert res.get_json()["suggestion"]["name"] == "White crew tee"
    # Confirm nothing was saved to the closet before user confirmation
    assert all_garments(tmp_path / "test.db") == []


def test_api_scan_handles_errors_and_invalid_files(tmp_path, monkeypatch):
    make_database(tmp_path, monkeypatch, [])
    client = app.test_client()

    # Fake image rejected before calling model
    bad = client.post(
        "/api/scan",
        data={"photo": (io.BytesIO(b"hello"), "bad.png")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400

    # Missing key -> 503
    def missing_key(_data, _mime):
        raise TaggerError("GEMINI_API_KEY is not set.", status_code=503)

    monkeypatch.setattr(web, "scan_garment", missing_key)
    res = client.post(
        "/api/scan",
        data={"photo": (io.BytesIO(PNG_BYTES), "tee.png")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 503
    assert "GEMINI_API_KEY" in res.get_json()["error"]


def test_pwa_manifest_icons_and_service_worker():
    client = app.test_client()

    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.get_json()["name"] == "Outfit Maker"

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    sw_text = sw.data.decode("utf-8")
    assert '"/api/"' in sw_text
    assert '"/uploads/"' in sw_text

    assert Path(web.app.static_folder, "icon-192.png").read_bytes().startswith(b"\x89PNG")
    assert Path(web.app.static_folder, "icon-512.png").read_bytes().startswith(b"\x89PNG")