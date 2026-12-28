import pytest

import auth
import web
from web import app


@pytest.fixture(autouse=True)
def reset_auth_state(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "correct-horse-battery")
    monkeypatch.delenv("PRODUCTION", raising=False)
    monkeypatch.delenv("PYTHONANYWHERE_DOMAIN", raising=False)
    monkeypatch.setattr(web, "login_limiter", auth.LoginRateLimiter())


def get_csrf(client):
    with client.session_transaction() as sess:
        return auth.ensure_csrf_token(sess)


def test_unauthenticated_pages_redirect_to_login():
    client = app.test_client()
    assert client.get("/").status_code == 302
    assert "/login" in client.get("/").headers["Location"]
    assert client.get("/closet").status_code == 302


def test_unauthenticated_api_and_uploads_return_401():
    client = app.test_client()
    assert client.get("/api/garments").status_code == 401
    assert client.get("/api/today?mode=casual").status_code == 401
    assert client.get("/api/geocode?q=boston").status_code == 401
    assert client.get("/api/favorites").status_code == 401
    assert client.get("/uploads/" + "a" * 32 + ".png").status_code == 401


def test_public_routes_remain_accessible():
    client = app.test_client()
    assert client.get("/health").status_code == 200
    assert client.get("/login").status_code == 200
    assert client.get("/manifest.webmanifest").status_code == 200
    assert client.get("/sw.js").status_code == 200


def test_login_requires_csrf_and_rejects_wrong_password():
    client = app.test_client()
    assert client.post("/login", data={"password": "correct-horse-battery"}).status_code == 403

    csrf = get_csrf(client)
    bad = client.post(
        "/login",
        data={"password": "wrong", "csrf_token": csrf},
    )
    assert bad.status_code == 401
    assert b"Wrong password" in bad.data


def test_login_succeeds_and_protects_mutations_with_csrf(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATABASE_PATH", tmp_path / "auth.db")
    client = app.test_client()
    csrf = get_csrf(client)

    res = client.post(
        "/login",
        data={"password": "correct-horse-battery", "csrf_token": csrf},
    )
    assert res.status_code == 302
    assert res.headers["Location"] == "/"
    cookie = res.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie

    # Authenticated GET works
    assert client.get("/api/garments").status_code == 200

    # Mutating API without CSRF is blocked
    no_csrf = client.post(
        "/api/garments",
        json={"name": "Tee", "category": "top", "color": "white", "season": "all"},
    )
    assert no_csrf.status_code == 403

    # Mutating API with session CSRF works
    new_csrf = get_csrf(client)
    with_csrf = client.post(
        "/api/garments",
        json={"name": "Tee", "category": "top", "color": "white", "season": "all"},
        headers={"X-CSRF-Token": new_csrf},
    )
    assert with_csrf.status_code == 201

    # Logout clears session
    out = client.post("/logout", data={"csrf_token": new_csrf})
    assert out.status_code == 302
    assert client.get("/api/garments").status_code == 401


def test_login_rate_limits_after_five_failures():
    now = [1000.0]
    limiter = auth.LoginRateLimiter(max_attempts=5, window_seconds=900, clock=lambda: now[0])
    web.login_limiter = limiter
    client = app.test_client()
    csrf = get_csrf(client)

    for _ in range(5):
        res = client.post("/login", data={"password": "wrong", "csrf_token": csrf})
        assert res.status_code == 401

    blocked = client.post(
        "/login",
        data={"password": "correct-horse-battery", "csrf_token": csrf},
    )
    assert blocked.status_code == 429
    assert b"Too many failed attempts" in blocked.data


def test_missing_app_password_returns_503(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    client = app.test_client()
    assert client.get("/login").status_code == 503


def test_production_requires_secret_key_and_disables_debug(monkeypatch):
    monkeypatch.setenv("PRODUCTION", "1")
    monkeypatch.delenv("FLASK_SECRET_KEY", raising=False)
    assert auth.is_production() is True
    assert auth.get_secret_key() is None
    assert web.app.config["DEBUG"] is False
