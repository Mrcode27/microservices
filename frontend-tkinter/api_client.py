"""
Thin REST client used by the Tkinter front end.

The front end never touches any service's data directly: it only calls
these HTTP endpoints. Any backend (Python, Java, ...) that exposes the same
endpoints can be plugged in by changing the URLs below or the environment
variables PRODUCT_SERVICE_URL, CUSTOMER_SERVICE_URL and ORDER_SERVICE_URL.
"""
import os

import requests

PRODUCT_SERVICE_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:8081")
ORDER_SERVICE_URL = os.environ.get("ORDER_SERVICE_URL", "http://localhost:5002")
CUSTOMER_SERVICE_URL = os.environ.get("CUSTOMER_SERVICE_URL", "http://localhost:8081")
TIMEOUT = 3  # seconds


class ApiError(Exception):
    """A service answered with an error or could not be reached."""


def _request(method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError(f"Service unavailable: {url}")
    try:
        data = response.json()
    except ValueError:
        raise ApiError(f"Invalid response from {url}")
    if not response.ok:
        message = data.get("error") if isinstance(data, dict) else None
        raise ApiError(message or f"HTTP {response.status_code} from {url}")
    return data


# ----- Product Service -----
def list_products():
    return _request("GET", f"{PRODUCT_SERVICE_URL}/products")


def create_product(name, price, stockQuantity):
    return _request("POST", f"{PRODUCT_SERVICE_URL}/products",
                    json={"name": name, "price": price, "stockQuantity": stockQuantity})


# ----- Customer Service -----
def list_customers():
    return _request("GET", f"{CUSTOMER_SERVICE_URL}/customers")


def create_customer(name, email):
    return _request("POST", f"{CUSTOMER_SERVICE_URL}/customers",
                    json={"name": name, "email": email})


# ----- Order Service -----
def list_orders():
    return _request("GET", f"{ORDER_SERVICE_URL}/api/orders")


def create_order(customer_id, product_id, quantity):
    return _request("POST", f"{ORDER_SERVICE_URL}/api/orders",
                    json={"customerId": customer_id, "productId": product_id, "quantity": quantity})


def cancel_order(order_id):
    return _request("POST", f"{ORDER_SERVICE_URL}/api/orders/{order_id}/cancel")


# ----- Health of every service -----
SERVICES = {
    "Product Service": PRODUCT_SERVICE_URL,
    "Order Service": ORDER_SERVICE_URL,
    "Customer Service": CUSTOMER_SERVICE_URL,
}


def service_status():
    """Return [(name, url, 'UP' | 'DOWN')] for every service."""
    result = []
    for name, url in SERVICES.items():
        try:
            _request("GET", f"{url}/health")
            result.append((name, url, "UP"))
        except ApiError:
            result.append((name, url, "DOWN"))
    return result
