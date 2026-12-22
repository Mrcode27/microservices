"""
Thin REST client used by the Tkinter front end.

The front end never touches any service's data directly: it only calls
these HTTP endpoints. Any backend (Java Spring Boot, Python, ...) that exposes
the same endpoints can be plugged in by changing the URLs below or the
environment variables PRODUCT_SERVICE_URL, CUSTOMER_SERVICE_URL,
ORDER_SERVICE_URL, REVIEW_SERVICE_URL and HEALTH_PATH.
"""
import os

import requests

PRODUCT_SERVICE_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:8081").rstrip("/")
REVIEW_SERVICE_URL = os.environ.get("REVIEW_SERVICE_URL", "http://localhost:5004").rstrip("/")
ORDER_SERVICE_URL = os.environ.get("ORDER_SERVICE_URL", "http://localhost:8081").rstrip("/")
CUSTOMER_SERVICE_URL = os.environ.get("CUSTOMER_SERVICE_URL", "http://localhost:8081").rstrip("/")
# Spring Boot Actuator exposes /actuator/health; use that if you have no /health endpoint.
HEALTH_PATH = os.environ.get("HEALTH_PATH", "/health")
TIMEOUT = 3  # seconds


class ApiError(Exception):
    """A service answered with an error or could not be reached."""


def _request(service, method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError(f"Not reachable: {service}") from None
    try:
        data = response.json() if response.content else None  # 204 has no body
    except ValueError:
        data = None
        if response.ok:
            raise ApiError(f"Invalid response from {service}") from None
    if not response.ok:
        message = None
        if isinstance(data, dict):
            # Spring Boot errors use "message"; Flask-style errors use "error".
            message = data.get("message") or data.get("error")
        raise ApiError(f"{service}: {message or 'HTTP ' + str(response.status_code)}")
    return data


# ----- Product Service -----
def list_products():
    return _request("Product Service", "GET", f"{PRODUCT_SERVICE_URL}/products")


def create_product(name, price, stock_quantity):
    return _request("Product Service", "POST", f"{PRODUCT_SERVICE_URL}/products",
                    json={"name": name, "price": price, "stockQuantity": stock_quantity})


# ----- Customer Service -----
def list_customers():
    return _request("Customer Service", "GET", f"{CUSTOMER_SERVICE_URL}/customers")


def create_customer(name, email):
    return _request("Customer Service", "POST", f"{CUSTOMER_SERVICE_URL}/customers",
                    json={"name": name, "email": email})


# ----- Order Service -----
def list_orders():
    return _request("Order Service", "GET", f"{ORDER_SERVICE_URL}/orders")


def create_order(customer_id, product_id, quantity):
    return _request("Order Service", "POST", f"{ORDER_SERVICE_URL}/orders",
                    json={"customerId": customer_id, "productId": product_id, "quantity": quantity})


def cancel_order(order_id):
    return _request("Order Service", "POST", f"{ORDER_SERVICE_URL}/orders/{order_id}/cancel")


# ----- Review Service (Flask + SQLite, in Docker) -----
def list_reviews():
    return _request("Review Service", "GET", f"{REVIEW_SERVICE_URL}/api/reviews")


def create_review(product_id, customer_id, rating, comment):
    return _request("Review Service", "POST", f"{REVIEW_SERVICE_URL}/api/reviews",
                    json={"productId": product_id, "customerId": customer_id,
                          "rating": rating, "comment": comment or None})


def delete_review(review_id):
    return _request("Review Service", "DELETE", f"{REVIEW_SERVICE_URL}/api/reviews/{review_id}")


# ----- Health of every service -----
SERVICES = {
    "Product Service": PRODUCT_SERVICE_URL,
    "Order Service": ORDER_SERVICE_URL,
    "Customer Service": CUSTOMER_SERVICE_URL,
    "Review Service": REVIEW_SERVICE_URL,
}


def service_status():
    """Return [(name, url, 'UP' | 'DOWN')] for every service."""
    result = []
    for name, url in SERVICES.items():
        try:
            _request(name, "GET", f"{url}{HEALTH_PATH}")
            result.append((name, url, "UP"))
        except ApiError:
            result.append((name, url, "DOWN"))
    return result
