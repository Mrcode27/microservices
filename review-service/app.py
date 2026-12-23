import os
import sqlite3

import requests
from flask import Flask, g, jsonify, request

DB_PATH = os.environ.get("DB_PATH", "reviews.db")
# Spring Boot Product Service. From inside Docker, "localhost" is the container itself,
# so docker-compose.yml sets this to http://host.docker.internal:8081.
PRODUCT_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:8081").rstrip("/")
PRODUCT_PATH = os.environ.get("PRODUCT_PATH", "/products")  # GET {PRODUCT_PATH}/{id}

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS reviews (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   product_id INTEGER NOT NULL,
                   customer_id INTEGER NOT NULL,
                   product_name TEXT,
                   rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                   comment TEXT,
                   created_at TEXT DEFAULT CURRENT_TIMESTAMP
               )"""
        )


def fetch_product(product_id):
    """Ask the Product Service (Spring Boot) for a product. None if unavailable."""
    try:
        r = requests.get(f"{PRODUCT_URL}{PRODUCT_PATH}/{product_id}", timeout=3)
        return (r.json() or None) if r.ok else None
    except (requests.RequestException, ValueError):
        return None


def with_products(rows):
    """Turn rows into dicts; add live product data when ?include=product is set."""
    reviews = [dict(r) for r in rows]
    if request.args.get("include") == "product":
        cache = {}
        for rev in reviews:
            pid = rev["product_id"]
            if pid not in cache:
                cache[pid] = fetch_product(pid)
            rev["product"] = cache[pid]  # null if the Product Service is down
    return reviews


def error(message, status):
    return jsonify({"error": message}), status


@app.get("/health")
def health():
    return jsonify({"status": "UP"})


@app.get("/api/reviews")
def list_reviews():
    product_id = request.args.get("product_id", type=int)
    if product_id is None:
        rows = get_db().execute("SELECT * FROM reviews").fetchall()
    else:
        rows = get_db().execute(
            "SELECT * FROM reviews WHERE product_id = ?", (product_id,)
        ).fetchall()
    return jsonify(with_products(rows))


@app.get("/api/reviews/<int:review_id>")
def get_review(review_id):
    row = get_db().execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if row is None:
        return error("Review not found", 404)
    return jsonify(with_products([row])[0])


@app.post("/api/reviews")
def create_review():
    data = request.get_json(silent=True) or {}
    product_id, customer_id, rating = (
        data.get("productId"), data.get("customerId"), data.get("rating"),
    )
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (product_id, customer_id, rating)):
        return error("productId, customerId and rating must be integers", 400)
    if not 1 <= rating <= 5: # type: ignore
        return error("rating must be between 1 and 5", 400)

    # Database per service: ask the Product Service instead of reading its tables.
    try:
        r = requests.get(f"{PRODUCT_URL}{PRODUCT_PATH}/{product_id}", timeout=3)
    except requests.RequestException:
        return error("Not reachable: Product Service", 503)
    if r.status_code == 404:
        return error("Product not found", 404)
    if not r.ok:
        return error("Product Service error", 502)
    try:
        product = r.json()  # e.g. {"name": "Laptop", "price": 899.0, "stockQuantity": 12}
    except ValueError:
        product = None  # Spring returns 200 with an empty body when orElse(null) finds nothing
    if not product:
        return error("Product not found", 404)

    db = get_db()
    cur = db.execute(
        "INSERT INTO reviews (product_id, customer_id, product_name, rating, comment)"
        " VALUES (?, ?, ?, ?, ?)",
        (product_id, customer_id, product.get("name"), rating, data.get("comment")),
    )
    db.commit()
    row = db.execute("SELECT * FROM reviews WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@app.delete("/api/reviews/<int:review_id>")
def delete_review(review_id):
    db = get_db()
    cur = db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    db.commit()
    if cur.rowcount == 0:
        return error("Review not found", 404)
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5004)
