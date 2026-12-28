import os
from pathlib import Path

from flask import Flask, redirect, render_template, request, send_from_directory, session

from auth import (
    LoginRateLimiter,
    check_password,
    ensure_csrf_token,
    get_app_password,
    get_secret_key,
    is_production,
    is_valid_csrf,
)
from closet import CATEGORIES, clean_mode, garment_from_data
from database import (
    add_favorite,
    add_garment,
    all_garments,
    delete_favorite,
    delete_garment,
    get_garment,
    init_db,
    list_favorites,
    load_closet,
    set_garment_photo,
    update_garment,
)
from outfits import (
    JACKET_TEMP_F,
    build_outfit,
    explain_no_outfit,
    seasons_for_temp,
)
from photos import (
    MAX_PHOTO_BYTES,
    PhotoError,
    delete_photo_file,
    is_safe_filename,
    save_photo,
    validate_photo_bytes,
)
from tagger import TaggerError, scan_garment
from weather import (
    ALBANY_LAT,
    ALBANY_LOCATION,
    ALBANY_LON,
    WeatherError,
    get_weather,
    search_cities,
)


BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_PHOTO_BYTES + 1024 * 1024
app.config["DEBUG"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = is_production()
SECRET_KEY = get_secret_key()
if SECRET_KEY:
    app.secret_key = SECRET_KEY

DATABASE_PATH = Path(os.environ.get("APP_DATABASE_PATH", BASE_DIR / "closet.db")).resolve()
UPLOAD_DIR = Path(os.environ.get("APP_UPLOAD_DIR", BASE_DIR / "uploads")).resolve()
FAVORITE_SLOT_ORDER = ["top", "bottom", "shoes", "jacket", "accessory"]
PUBLIC_PATHS = {"/health", "/login", "/manifest.webmanifest", "/sw.js"}
MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
login_limiter = LoginRateLimiter()


def filter_value(name):
    value = request.args.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def garment_json(garment):
    data = {"id": garment.id, **garment.to_dict()}
    if garment.photo:
        data["photo_url"] = f"/uploads/{garment.photo}"
    return data


def favorite_json(row, garments_by_id):
    slots = row["slots"]
    ordered_slots = [slot for slot in FAVORITE_SLOT_ORDER if slot in slots]
    extra_slots = [slot for slot in slots if slot not in FAVORITE_SLOT_ORDER]
    items = []
    for slot in ordered_slots + extra_slots:
        garment_id = slots[slot]
        garment = garments_by_id.get(garment_id)
        items.append(
            {
                "slot": slot,
                "garment_id": garment_id,
                "garment": garment_json(garment) if garment else None,
                "missing": garment is None,
            }
        )
    return {
        "id": row["id"],
        "mode": row["mode"],
        "created_at": row["created_at"],
        "items": items,
    }


@app.errorhandler(413)
def handle_file_too_large(_error):
    return {"error": "Photo must be 5 MB or smaller."}, 413


@app.route("/manifest.webmanifest")
def manifest():
    return send_from_directory(
        app.static_folder,
        "manifest.webmanifest",
        mimetype="application/manifest+json",
    )


@app.route("/sw.js")
def service_worker():
    return send_from_directory(
        app.static_folder,
        "sw.js",
        mimetype="application/javascript",
    )


@app.route("/uploads/<filename>")
def uploaded_photo(filename):
    if not is_safe_filename(filename):
        return {"error": "photo not found."}, 404
    upload_path = Path(UPLOAD_DIR)
    if not (upload_path / filename).is_file():
        return {"error": "photo not found."}, 404
    return send_from_directory(upload_path, filename)


@app.before_request
def protect_routes():
    path = request.path
    if path.startswith("/static/") or path in PUBLIC_PATHS:
        if request.method == "POST" and path == "/login":
            submitted_csrf = request.form.get("csrf_token", "")
            if not is_valid_csrf(session, submitted_csrf):
                return (
                    render_template(
                        "login.html",
                        csrf_token=ensure_csrf_token(session),
                        error="Security check failed. Refresh the page and try again.",
                    ),
                    403,
                )
        return None

    if not session.get("authenticated"):
        if path.startswith("/api/") or path.startswith("/uploads/"):
            return {"error": "Sign in required."}, 401
        return redirect("/login")

    if request.method in MUTATING_METHODS:
        submitted_csrf = (
            request.headers.get("X-CSRF-Token")
            or request.form.get("csrf_token")
            or ""
        )
        if not is_valid_csrf(session, submitted_csrf):
            return {
                "error": "Security check failed. Refresh the page and try again."
            }, 403
    return None


@app.route("/login", methods=["GET"])
def login_page():
    if session.get("authenticated"):
        return redirect("/")
    if is_production() and not app.secret_key:
        return (
            render_template(
                "login.html",
                csrf_token="",
                error="Server is missing FLASK_SECRET_KEY. Ask the site owner to set it.",
            ),
            503,
        )
    if not get_app_password():
        return (
            render_template(
                "login.html",
                csrf_token=ensure_csrf_token(session),
                error="Server is missing APP_PASSWORD. Set it in your environment to sign in.",
            ),
            503,
        )
    return render_template("login.html", csrf_token=ensure_csrf_token(session), error=None)


@app.route("/login", methods=["POST"])
def login_submit():
    if is_production() and not app.secret_key:
        return (
            render_template(
                "login.html",
                csrf_token="",
                error="Server is missing FLASK_SECRET_KEY. Ask the site owner to set it.",
            ),
            503,
        )
    configured_password = get_app_password()
    if not configured_password:
        return (
            render_template(
                "login.html",
                csrf_token=ensure_csrf_token(session),
                error="Server is missing APP_PASSWORD. Set it in your environment to sign in.",
            ),
            503,
        )

    client_key = request.remote_addr or "unknown"
    blocked, retry_after = login_limiter.is_blocked(client_key)
    if blocked:
        minutes = max(1, (retry_after + 59) // 60)
        return (
            render_template(
                "login.html",
                csrf_token=ensure_csrf_token(session),
                error=f"Too many failed attempts. Wait about {minutes} minute(s) and try again.",
            ),
            429,
        )

    submitted_password = request.form.get("password", "")
    if not check_password(submitted_password, configured_password):
        login_limiter.record_failure(client_key)
        return (
            render_template(
                "login.html",
                csrf_token=ensure_csrf_token(session),
                error="Wrong password. Please try again.",
            ),
            401,
        )

    login_limiter.reset(client_key)
    session.clear()
    session["authenticated"] = True
    ensure_csrf_token(session)
    return redirect("/")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def home():
    return render_template("index.html", csrf_token=ensure_csrf_token(session))


@app.route("/health")
def health():
    return {"status": "ok"}


@app.route("/closet")
def closet_page():
    closet = load_closet(DATABASE_PATH)
    return render_template("closet.html", garments=closet.garments)


@app.route("/api/garments")
def api_garments():
    closet = load_closet(DATABASE_PATH)
    garments = closet.search(
        name=filter_value("name"),
        category=filter_value("category"),
        color=filter_value("color"),
        season=filter_value("season"),
        mode=filter_value("mode"),
    )
    return {"garments": [garment_json(garment) for garment in garments]}


@app.route("/api/garments", methods=["POST"])
def api_add_garment():
    data = request.get_json(silent=True)
    try:
        garment = garment_from_data(data)
    except ValueError as error:
        return {"error": str(error)}, 400

    init_db(DATABASE_PATH)
    garment_id = add_garment(DATABASE_PATH, garment)
    garment.id = garment_id
    return {"id": garment_id, "garment": garment_json(garment)}, 201


@app.route("/api/garments/<int:garment_id>", methods=["DELETE"])
def api_delete_garment(garment_id):
    existing = get_garment(DATABASE_PATH, garment_id)
    if existing is None or not delete_garment(DATABASE_PATH, garment_id):
        return {"error": "garment not found."}, 404
    if existing.photo:
        delete_photo_file(UPLOAD_DIR, existing.photo)
    return {"deleted": garment_id}


@app.route("/api/garments/<int:garment_id>/photo", methods=["POST"])
def api_upload_garment_photo(garment_id):
    existing = get_garment(DATABASE_PATH, garment_id)
    if existing is None:
        return {"error": "garment not found."}, 404

    upload = request.files.get("photo")
    if upload is None:
        return {"error": "photo file is required."}, 400

    data = upload.read(MAX_PHOTO_BYTES + 1)
    try:
        filename = save_photo(UPLOAD_DIR, data)
    except PhotoError as error:
        return {"error": str(error)}, error.status_code

    set_garment_photo(DATABASE_PATH, garment_id, filename)
    if existing.photo:
        delete_photo_file(UPLOAD_DIR, existing.photo)

    updated = get_garment(DATABASE_PATH, garment_id)
    return {"photo_url": f"/uploads/{filename}", "garment": garment_json(updated)}


@app.route("/api/garments/<int:garment_id>/photo", methods=["DELETE"])
def api_delete_garment_photo(garment_id):
    existing = get_garment(DATABASE_PATH, garment_id)
    if existing is None:
        return {"error": "garment not found."}, 404

    set_garment_photo(DATABASE_PATH, garment_id, None)
    if existing.photo:
        delete_photo_file(UPLOAD_DIR, existing.photo)

    updated = get_garment(DATABASE_PATH, garment_id)
    return {"garment": garment_json(updated)}


@app.route("/api/garments/<int:garment_id>", methods=["PUT"])
def api_update_garment(garment_id):
    data = request.get_json(silent=True)
    try:
        garment = garment_from_data(data)
    except ValueError as error:
        return {"error": str(error)}, 400

    if not update_garment(DATABASE_PATH, garment_id, garment):
        return {"error": "garment not found."}, 404
    updated = get_garment(DATABASE_PATH, garment_id)
    return {"garment": garment_json(updated)}


@app.route("/api/modes")
def api_modes():
    closet = load_closet(DATABASE_PATH)
    return {"modes": closet.known_modes()}


@app.route("/api/outfit")
def api_outfit():
    mode = filter_value("mode")
    if mode is None:
        return {"error": "mode is required."}, 400

    mode = clean_mode(mode)
    closet = load_closet(DATABASE_PATH)
    outfit = build_outfit(closet, mode)
    if outfit is None:
        return {"outfit": None, "reason": explain_no_outfit(closet, mode)}

    return {
        "outfit": {
            slot: garment_json(garment) for slot, garment in outfit.items()
        },
        "reason": None,
    }


def parse_location_args():
    raw_lat = filter_value("lat")
    raw_lon = filter_value("lon")
    raw_label = filter_value("location")

    if raw_lat is None and raw_lon is None:
        return ALBANY_LOCATION, ALBANY_LAT, ALBANY_LON
    if raw_lat is None or raw_lon is None:
        raise ValueError("Both lat and lon are required when setting a location.")

    try:
        lat = float(raw_lat)
        lon = float(raw_lon)
    except ValueError as error:
        raise ValueError("lat and lon must be valid numbers.") from error

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        raise ValueError("lat must be -90 to 90 and lon must be -180 to 180.")

    label = raw_label[:120] if raw_label else f"{lat:.2f}, {lon:.2f}"
    return label, lat, lon


@app.route("/api/geocode")
def api_geocode():
    query = filter_value("q")
    if query is None:
        return {"error": "city query is required."}, 400
    try:
        results = search_cities(query)
    except WeatherError as error:
        return {"error": str(error)}, 502
    return {"results": results}


@app.route("/api/today")
def api_today():
    mode = filter_value("mode")
    if mode is None:
        return {"error": "mode is required."}, 400

    try:
        location, latitude, longitude = parse_location_args()
    except ValueError as error:
        return {"error": str(error)}, 400

    mode = clean_mode(mode)
    closet = load_closet(DATABASE_PATH)

    weather = None
    seasons = None
    weather_error = None
    include_jacket = False
    try:
        weather = get_weather(
            location=location,
            latitude=latitude,
            longitude=longitude,
        )
        seasons = seasons_for_temp(weather["temp_f"])
        include_jacket = weather["temp_f"] < JACKET_TEMP_F
    except WeatherError as error:
        weather_error = str(error)

    outfit = build_outfit(
        closet,
        mode,
        seasons=seasons,
        include_jacket=include_jacket,
    )
    if outfit is None:
        return {
            "weather": weather,
            "seasons": seasons,
            "outfit": None,
            "reason": explain_no_outfit(closet, mode, seasons=seasons),
            "weather_error": weather_error,
        }

    return {
        "weather": weather,
        "seasons": seasons,
        "outfit": {
            slot: garment_json(garment) for slot, garment in outfit.items()
        },
        "reason": None,
        "weather_error": weather_error,
    }


@app.route("/api/favorites")
def api_favorites():
    init_db(DATABASE_PATH)
    garments_by_id = {garment.id: garment for garment in all_garments(DATABASE_PATH)}
    rows = list_favorites(DATABASE_PATH)
    return {
        "favorites": [favorite_json(row, garments_by_id) for row in rows]
    }


@app.route("/api/favorites", methods=["POST"])
def api_add_favorite():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "favorite data must be an object."}, 400

    raw_mode = data.get("mode")
    if not isinstance(raw_mode, str) or not raw_mode.strip():
        return {"error": "mode is required."}, 400
    mode = clean_mode(raw_mode)

    raw_outfit = data.get("outfit")
    if not isinstance(raw_outfit, dict) or not raw_outfit:
        return {"error": "outfit slots are required."}, 400

    slots = {}
    for slot, garment_id in raw_outfit.items():
        if slot not in CATEGORIES:
            return {"error": f"invalid slot: {slot}."}, 400
        if isinstance(garment_id, bool) or not isinstance(garment_id, int) or garment_id <= 0:
            return {"error": f"invalid garment id for {slot}."}, 400
        slots[slot] = garment_id

    favorite_id, created_at = add_favorite(DATABASE_PATH, mode, slots)
    garments_by_id = {garment.id: garment for garment in all_garments(DATABASE_PATH)}
    row = {
        "id": favorite_id,
        "mode": mode,
        "slots": slots,
        "created_at": created_at,
    }
    return {"id": favorite_id, "favorite": favorite_json(row, garments_by_id)}, 201


@app.route("/api/favorites/<int:favorite_id>", methods=["DELETE"])
def api_delete_favorite(favorite_id):
    if not delete_favorite(DATABASE_PATH, favorite_id):
        return {"error": "favorite not found."}, 404
    return {"deleted": favorite_id}


@app.route("/api/scan", methods=["POST"])
def api_scan_photo():
    upload = request.files.get("photo")
    if upload is None:
        return {"error": "photo file is required."}, 400

    data = upload.read(MAX_PHOTO_BYTES + 1)
    try:
        _ext, mime_type = validate_photo_bytes(data)
    except PhotoError as error:
        return {"error": str(error)}, error.status_code

    try:
        suggestion = scan_garment(data, mime_type)
    except TaggerError as error:
        return {"error": str(error)}, error.status_code

    return {"suggestion": suggestion}