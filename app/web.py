from pathlib import Path

from flask import Flask, render_template, request, send_from_directory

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
from weather import WeatherError, get_weather


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_PHOTO_BYTES + 1024 * 1024
DATABASE_PATH = Path(__file__).parent / "closet.db"
UPLOAD_DIR = Path(__file__).parent / "uploads"
FAVORITE_SLOT_ORDER = ["top", "bottom", "shoes", "jacket", "accessory"]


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


@app.route("/")
def home():
    return render_template("index.html")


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


@app.route("/api/today")
def api_today():
    mode = filter_value("mode")
    if mode is None:
        return {"error": "mode is required."}, 400

    mode = clean_mode(mode)
    closet = load_closet(DATABASE_PATH)

    weather = None
    seasons = None
    weather_error = None
    include_jacket = False
    try:
        weather = get_weather()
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