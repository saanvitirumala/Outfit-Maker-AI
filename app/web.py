from pathlib import Path

from flask import Flask, render_template

from closet import Closet


app = Flask(__name__)
CLOSET_PATH = Path(__file__).parent / "closet.json"


@app.route("/")
def home():
    return "Outfit Maker - Find your perfect look"


@app.route("/health")
def health():
    return {"status": "ok"}


@app.route("/closet")
def closet_page():
    closet = Closet.load(CLOSET_PATH)
    return render_template("closet.html", garments=closet.garments)