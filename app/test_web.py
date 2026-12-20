import web

from closet import Garment
from database import add_garment, init_db
from web import app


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