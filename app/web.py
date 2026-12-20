from pathlib import Path

from flask import Flask, render_template

from database import load_closet


app = Flask(__name__)
DATABASE_PATH = Path(__file__).parent / "closet.db"


@app.route("/")
def home():
    return "Outfit Maker - Find your perfect look"


@app.route("/health")
def health():
    return {"status": "ok"}


@app.route("/closet")
def closet_page():
    closet = load_closet(DATABASE_PATH)
    return render_template("closet.html", garments=closet.garments)