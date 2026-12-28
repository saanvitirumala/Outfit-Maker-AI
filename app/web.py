from pathlib import Path

from flask import Flask, render_template, request

from closet import clean_mode, garment_from_data
from database import (
    add_garment,
    delete_garment,
    init_db,
    load_closet,
    update_garment,
)
from outfits import (
    JACKET_TEMP_F,
    build_outfit,
    explain_no_outfit,
    seasons_for_temp,
)
from weather import WeatherError, get_weather


app = Flask(__name__)
DATABASE_PATH = Path(__file__).parent / "closet.db"


def filter_value(name):
    value = request.args.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def garment_json(garment):
    return {"id": garment.id, **garment.to_dict()}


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
    if not delete_garment(DATABASE_PATH, garment_id):
        return {"error": "garment not found."}, 404
    return {"deleted": garment_id}


@app.route("/api/garments/<int:garment_id>", methods=["PUT"])
def api_update_garment(garment_id):
    data = request.get_json(silent=True)
    try:
        garment = garment_from_data(data)
    except ValueError as error:
        return {"error": str(error)}, 400

    if not update_garment(DATABASE_PATH, garment_id, garment):
        return {"error": "garment not found."}, 404
    garment.id = garment_id
    return {"garment": garment_json(garment)}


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