import web

from closet import Closet, Garment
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
    path = tmp_path / "closet.json"
    closet = Closet()
    closet.add(Garment("White tee", "top", "white", "summer"))
    closet.save(path)
    monkeypatch.setattr(web, "CLOSET_PATH", path)

    response = app.test_client().get("/closet")

    assert response.status_code == 200
    assert b"White tee" in response.data


def test_closet_page_shows_empty_message(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "CLOSET_PATH", tmp_path / "missing.json")

    response = app.test_client().get("/closet")

    assert b"Your closet is empty." in response.data


def test_closet_page_escapes_html(tmp_path, monkeypatch):
    path = tmp_path / "closet.json"
    closet = Closet()
    closet.add(Garment("<b>Bold</b>", "top", "white", "summer"))
    closet.save(path)
    monkeypatch.setattr(web, "CLOSET_PATH", path)

    response = app.test_client().get("/closet")

    assert b"&lt;b&gt;" in response.data
    assert b"<b>Bold</b>" not in response.data