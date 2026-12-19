"""
Customer Service (Python / Flask)
---------------------------------
Owns customer data. No other service may change it directly.

    GET    /health                     -> liveness check
    GET    /api/customers              -> list all customers
    GET    /api/customers/<id>         -> one customer
    POST   /api/customers              -> create {"name": "...", "email": "..."}
"""
import os
import re
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_lock = threading.Lock()
_customers = {
    1: {"id": 1, "name": "Alice Martin", "email": "alice@example.com"},
    2: {"id": 2, "name": "Bob Kamga", "email": "bob@example.com"},
}
_next_id = 3


def _error(message, status):
    return jsonify({"error": message}), status


@app.get("/health")
def health():
    return jsonify({"service": "customer-service", "status": "UP"})


@app.get("/api/customers")
def list_customers():
    with _lock:
        return jsonify(list(_customers.values()))


@app.get("/api/customers/<int:customer_id>")
def get_customer(customer_id):
    with _lock:
        customer = _customers.get(customer_id)
    if customer is None:
        return _error(f"Customer {customer_id} not found", 404)
    return jsonify(customer)


@app.post("/api/customers")
def create_customer():
    global _next_id
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    if not name:
        return _error("'name' is required", 400)
    if not EMAIL.match(email):
        return _error("'email' must be a valid email address", 400)

    with _lock:
        if any(c["email"] == email for c in _customers.values()):
            return _error(f"A customer with email {email} already exists", 409)
        customer = {"id": _next_id, "name": name, "email": email}
        _customers[_next_id] = customer
        _next_id += 1
    return jsonify(customer), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5003)))
