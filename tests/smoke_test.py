"""
End-to-end smoke test: run it while the three services are up.

    python tests/smoke_test.py

It uses the same API client as the Tkinter front end, so it also checks
that the front end's calls work.
"""
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "frontend-tkinter"))
import api_client as api  # noqa: E402

failures = 0


def check(name, condition):
    global failures
    print(("PASS  " if condition else "FAIL  ") + name)
    failures += 0 if condition else 1


def status_code(method, url, **kwargs):
    return requests.request(method, url, timeout=3, **kwargs).status_code


# Health of every service
check("all three services are UP", all(state == "UP" for _, _, state in api.service_status()))
health = requests.get(f"{api.ORDER_SERVICE_URL}/health", timeout=3).json()
check("order-service reaches product + customer services",
      health["productService"] == "UP" and health["customerService"] == "UP")

# Create data in the Product and Customer services
product = api.create_product("Test Keyboard", 19.99, 3)
check("create product", product["stock"] == 3)
customer = api.create_customer("Test User", "test.user@example.com")
check("create customer", customer["name"] == "Test User")
check("duplicate email -> 409",
      status_code("POST", f"{api.CUSTOMER_SERVICE_URL}/api/customers",
                  json={"name": "X", "email": "test.user@example.com"}) == 409)
check("invalid email -> 400",
      status_code("POST", f"{api.CUSTOMER_SERVICE_URL}/api/customers",
                  json={"name": "X", "email": "nope"}) == 400)

# Order: Order Service calls the Customer and Product services
order = api.create_order(customer["id"], product["id"], 2)
check("create order: total 39.98", order["total"] == 39.98)
check("order carries customer and product names",
      order["customerName"] == "Test User" and order["productName"] == "Test Keyboard")
stock = next(p for p in api.list_products() if p["id"] == product["id"])["stock"]
check("stock reduced in Product Service (3 -> 1)", stock == 1)

# Business rules enforced across services
orders_url = f"{api.ORDER_SERVICE_URL}/api/orders"
check("too much quantity -> 409",
      status_code("POST", orders_url, json={"customerId": customer["id"], "productId": product["id"], "quantity": 5}) == 409)
check("unknown product -> 404",
      status_code("POST", orders_url, json={"customerId": customer["id"], "productId": 9999, "quantity": 1}) == 404)
check("unknown customer -> 404",
      status_code("POST", orders_url, json={"customerId": 9999, "productId": product["id"], "quantity": 1}) == 404)
check("invalid body -> 400",
      status_code("POST", orders_url, data="not json", headers={"Content-Type": "application/json"}) == 400)

# Cancel = compensating action (stock goes back to the Product Service)
check("cancel order", api.cancel_order(order["id"])["status"] == "CANCELLED")
stock = next(p for p in api.list_products() if p["id"] == product["id"])["stock"]
check("stock released back (1 -> 3)", stock == 3)
check("cancel twice -> 409", status_code("POST", f"{orders_url}/{order['id']}/cancel") == 409)

print(f"\n{'ALL TESTS PASSED' if failures == 0 else f'{failures} TEST(S) FAILED'}")
sys.exit(1 if failures else 0)
