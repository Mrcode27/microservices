"""
Product Service (Python / Flask)
--------------------------------
Owns the product catalogue and the stock levels. It is the ONLY service
allowed to change product data ("database per service" principle).

Other services (e.g. the Java Order Service) talk to it over REST/JSON:

    GET    /health                         -> liveness check
    GET    /api/products                   -> list all products
    GET    /api/products/<id>              -> one product
    POST   /api/products                   -> create a product
    POST   /api/products/<id>/reserve      -> reserve stock (used by Java)
    POST   /api/products/<id>/release      -> give stock back (compensation)
"""
import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

# In-memory "database" private to this service. A lock keeps stock updates
# consistent when several requests arrive at the same time.
_lock = threading.Lock()
_products = {
    1: {"id": 1, "name": "Laptop", "price": 750.00, "stock": 10},
    2: {"id": 2, "name": "Smartphone", "price": 320.50, "stock": 25},
    3: {"id": 3, "name": "Headphones", "price": 45.99, "stock": 50},
}
_next_id = 4


def _error(message, status):
    return jsonify({"error": message}), status


@app.get("/health")
def health():
    return jsonify({"service": "product-service", "status": "UP"})


@app.get("/api/products")
def list_products():
    with _lock:
        return jsonify(list(_products.values()))


@app.get("/api/products/<int:product_id>")
def get_product(product_id):
    with _lock:
        product = _products.get(product_id)
    if product is None:
        return _error(f"Product {product_id} not found", 404)
    return jsonify(product)


@app.post("/api/products")
def create_product():
    global _next_id
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    try:
        price = float(data.get("price"))
        stock = int(data.get("stock", 0))
    except (TypeError, ValueError):
        return _error("'price' must be a number and 'stock' an integer", 400)
    if not name or price < 0 or stock < 0:
        return _error("'name' is required; price and stock must be >= 0", 400)

    with _lock:
        product = {"id": _next_id, "name": name, "price": round(price, 2), "stock": stock}
        _products[_next_id] = product
        _next_id += 1
    return jsonify(product), 201


def _quantity_from_body():
    data = request.get_json(silent=True) or {}
    try:
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return None
    return quantity if quantity > 0 else None


@app.post("/api/products/<int:product_id>/reserve")
def reserve_stock(product_id):
    """Atomically take `quantity` units out of stock. Called by the Java Order Service."""
    quantity = _quantity_from_body()
    if quantity is None:
        return _error("'quantity' must be a positive integer", 400)
    with _lock:
        product = _products.get(product_id)
        if product is None:
            return _error(f"Product {product_id} not found", 404)
        if product["stock"] < quantity:
            return _error(
                f"Not enough stock for '{product['name']}' (available: {product['stock']})", 409
            )
        product["stock"] -= quantity
        return jsonify(product)


@app.post("/api/products/<int:product_id>/release")
def release_stock(product_id):
    """Put stock back, e.g. when an order is cancelled (compensating action)."""
    quantity = _quantity_from_body()
    if quantity is None:
        return _error("'quantity' must be a positive integer", 400)
    with _lock:
        product = _products.get(product_id)
        if product is None:
            return _error(f"Product {product_id} not found", 404)
        product["stock"] += quantity
        return jsonify(product)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port)
