"""
Order Service (Python / Flask)
------------------------------
Owns customer orders. To place an order it talks to the two other services
over REST/JSON:

    Customer Service  (CUSTOMER_SERVICE_URL, default http://localhost:5003)
        -> checks that the customer exists
    Product Service   (PRODUCT_SERVICE_URL, default http://localhost:5001)
        -> reserves stock and returns the price

Endpoints:
    GET  /health                    -> liveness + whether dependencies are reachable
    GET  /api/orders                -> list orders
    GET  /api/orders/<id>           -> one order
    POST /api/orders                -> {"customerId": 1, "productId": 2, "quantity": 3}
    POST /api/orders/<id>/cancel    -> cancel and give the stock back
"""
import os
import threading
from datetime import datetime, timezone

import requests
from flask import Flask, jsonify, request

PRODUCT_SERVICE_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:5001")
CUSTOMER_SERVICE_URL = os.environ.get("CUSTOMER_SERVICE_URL", "http://localhost:5003")
TIMEOUT = 3  # seconds

app = Flask(__name__)

_lock = threading.Lock()
_orders = {}
_next_id = 1


class DependencyError(Exception):
    """Another service answered with an error, or could not be reached."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def call(method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        raise DependencyError(503, f"Service unavailable: {url}")
    try:
        data = response.json()
    except ValueError:
        raise DependencyError(502, f"Invalid response from {url}")
    if not response.ok:
        message = data.get("error") if isinstance(data, dict) else None
        raise DependencyError(response.status_code, message or f"HTTP {response.status_code} from {url}")
    return data


def _error(message, status):
    return jsonify({"error": message}), status


def _positive_int(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return None
    return value


@app.get("/health")
def health():
    def is_up(url):
        try:
            return requests.get(f"{url}/health", timeout=TIMEOUT).ok
        except requests.RequestException:
            return False

    return jsonify({
        "service": "order-service",
        "status": "UP",
        "productService": "UP" if is_up(PRODUCT_SERVICE_URL) else "DOWN",
        "customerService": "UP" if is_up(CUSTOMER_SERVICE_URL) else "DOWN",
    })


@app.get("/api/orders")
def list_orders():
    with _lock:
        return jsonify(sorted(_orders.values(), key=lambda o: o["id"]))


@app.get("/api/orders/<int:order_id>")
def get_order(order_id):
    with _lock:
        order = _orders.get(order_id)
    if order is None:
        return _error(f"Order {order_id} not found", 404)
    return jsonify(order)


@app.post("/api/orders")
def create_order():
    global _next_id
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("Body must be a JSON object", 400)
    customer_id = _positive_int(data.get("customerId"))
    product_id = _positive_int(data.get("productId"))
    quantity = _positive_int(data.get("quantity"))
    if not (customer_id and product_id and quantity):
        return _error("'customerId', 'productId' and 'quantity' must be positive integers", 400)

    try:
        # 1. Ask the Customer Service who the customer is
        customer = call("GET", f"{CUSTOMER_SERVICE_URL}/api/customers/{customer_id}")
        # 2. Ask the Product Service to reserve the stock (atomic on its side)
        product = call("POST", f"{PRODUCT_SERVICE_URL}/api/products/{product_id}/reserve",
                       json={"quantity": quantity})
    except DependencyError as e:
        status = e.status if e.status in (400, 404, 409) else 503
        return _error(e.message, status)

    # 3. Save the order in OUR own data store
    with _lock:
        order = {
            "id": _next_id,
            "customerId": customer["id"],
            "customerName": customer["name"],
            "productId": product["id"],
            "productName": product["name"],
            "quantity": quantity,
            "unitPrice": product["price"],
            "total": round(product["price"] * quantity, 2),
            "status": "CONFIRMED",
            "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        _orders[_next_id] = order
        _next_id += 1
    return jsonify(order), 201


@app.post("/api/orders/<int:order_id>/cancel")
def cancel_order(order_id):
    with _lock:
        order = _orders.get(order_id)
        if order is None:
            return _error(f"Order {order_id} not found", 404)
        if order["status"] != "CONFIRMED":
            return _error(f"Order {order_id} is already cancelled", 409)
        order["status"] = "CANCELLING"  # stops a second cancel running at the same time

    try:
        # Compensating action: give the stock back to the Product Service
        call("POST", f"{PRODUCT_SERVICE_URL}/api/products/{order['productId']}/release",
             json={"quantity": order["quantity"]})
    except DependencyError as e:
        with _lock:
            order["status"] = "CONFIRMED"
        return _error(f"Could not cancel: {e.message}", 503)

    with _lock:
        order["status"] = "CANCELLED"
        return jsonify(order)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5002)))
