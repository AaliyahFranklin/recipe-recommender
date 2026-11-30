import configparser
import json
import os

import requests
from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, jsonify, render_template, request
from pymongo import MongoClient

app = Flask(__name__)

# Secrets come from credentials.ini. Copy credentials.ini.example to make it.
# If the file is missing, read() does nothing and the defaults below are used.
parser = configparser.ConfigParser(interpolation=None)
parser.read(os.path.join(os.path.dirname(__file__), "credentials.ini"))
settings = parser["DEFAULT"]

GEMINI_API_KEY = settings.get("GEMINI_API_KEY", "")
GEMINI_MODEL = settings.get("GEMINI_MODEL", "gemini-3.5-flash")
MONGO_HOST = os.environ.get("MONGO_HOST", "db")  # "db" is the Mongo service name in docker-compose

client = MongoClient(MONGO_HOST, 27017)
favorites = client.recipesdb.favorites  # database "recipesdb", collection "favorites"

NUM_RECIPES = 9  # how many recipes to ask the AI for
# ---------- Helpers ----------

def clean_recipe(data):
    """Check that data looks like a recipe. Returns a clean dict, or None if it's bad."""
    if not isinstance(data, dict):
        return None
    title = data.get("title")
    ingredients = data.get("ingredients")
    steps = data.get("steps")
    if not isinstance(title, str) or not title.strip():
        return None
    for field in (ingredients, steps):
        if not isinstance(field, list) or not all(isinstance(x, str) for x in field):
            return None
    return {"title": title.strip()[:200], "ingredients": ingredients[:50], "steps": steps[:30]}


def with_id(doc):
    """Mongo's _id is an ObjectId, which JSON can't hold. Swap it for a plain string called id."""
    doc["id"] = str(doc.pop("_id"))
    return doc


def to_object_id(id_string):
    """Turn the id from the URL back into an ObjectId. Returns None if it isn't a valid id."""
    try:
        return ObjectId(id_string)
    except InvalidId:
        return None


def ask_gemini(ingredients):
    """Send the ingredients to Gemini and return a list of clean recipe dicts."""
    if not GEMINI_API_KEY:
        raise RuntimeError("No GEMINI_API_KEY set. Add it to your .env file and restart.")

    prompt = (
        f"Suggest {NUM_RECIPES} simple recipes that use mostly these ingredients: " + ", ".join(ingredients) + ". "
        "Ignore anything that is not a real food ingredient. If none of it is food, reply with an empty list []. "
        "Reply with ONLY a JSON list. Each item must look like "
        '{"title": "...", "ingredients": ["..."], "steps": ["..."]}.'
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    response = requests.post(
        url,
        headers={"x-goog-api-key": GEMINI_API_KEY},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=30,
    )
    response.raise_for_status()  # turns HTTP errors (bad key, rate limit) into exceptions

    text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    items = json.loads(text)
    if items == []:  # the AI says none of it was food
        return []
    recipes = [clean_recipe(item) for item in items]
    recipes = [r for r in recipes if r is not None]  # drop anything that failed the check
    if not recipes:
        raise ValueError("The AI reply had no usable recipes.")
    return recipes


# ---------- Page ----------

@app.route("/")
def home():
    return render_template("index.html")


# ---------- API: AI suggestions ----------

@app.route("/api/recipes", methods=["POST"])
def suggest_recipes():
    data = request.get_json(silent=True) or {}
    items = data.get("items")
    if not isinstance(items, list) or not items or not all(isinstance(i, str) for i in items):
        return jsonify(error="Add at least one ingredient."), 400
    try:
        recipes = ask_gemini(items[:20])
    except RuntimeError as err:  # missing key
        return jsonify(error=str(err)), 500
    except Exception as err:  # anything else: log it, show a friendly message
        print("AI error:", err, flush=True)
        return jsonify(error="Couldn't get recipes right now. Try again in a moment."), 502

    if not recipes:  # the AI said none of it was food
        return jsonify(error="Those don't look like ingredients. Try something like eggs or rice."), 400
    return jsonify(result=recipes)


# ---------- API: favorites (CRUD) ----------

@app.route("/api/favorites", methods=["GET"])  # Read
def list_favorites():
    return jsonify(result=[with_id(doc) for doc in favorites.find()])


@app.route("/api/favorites", methods=["POST"])  # Create
def add_favorite():
    recipe = clean_recipe(request.get_json(silent=True))
    if recipe is None:
        return jsonify(error="That doesn't look like a recipe."), 400
    recipe["note"] = ""
    favorites.insert_one(recipe)  # also adds recipe["_id"]
    return jsonify(result=with_id(recipe)), 201


@app.route("/api/favorites/<recipe_id>", methods=["PUT"])  # Update (the note)
def update_note(recipe_id):
    note = (request.get_json(silent=True) or {}).get("note")
    if not isinstance(note, str) or len(note) > 500:
        return jsonify(error="Note must be text, up to 500 characters."), 400
    oid = to_object_id(recipe_id)
    if oid is None or favorites.update_one({"_id": oid}, {"$set": {"note": note}}).matched_count == 0:
        return jsonify(error="Favorite not found."), 404
    return jsonify(result="ok")


@app.route("/api/favorites/<recipe_id>", methods=["DELETE"])  # Delete
def delete_favorite(recipe_id):
    oid = to_object_id(recipe_id)
    if oid is None or favorites.delete_one({"_id": oid}).deleted_count == 0:
        return jsonify(error="Favorite not found."), 404
    return jsonify(result="ok")


if __name__ == "__main__":
    # host 0.0.0.0 lets your browser reach Flask from outside the container
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
