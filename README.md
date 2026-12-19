# Group 12: Microservices in Python

Advanced Software Engineering project: **describe and develop microservices.**

- 📄 **Exposé (theory):** [`docs/EXPOSE_MICROSERVICES.md`](docs/EXPOSE_MICROSERVICES.md)
- 💻 **Demo:** a small online shop made of **3 Python microservices** and a **Tkinter desktop front end**
- ☕ **Java team:** [`docs/JAVA_INTEGRATION.md`](docs/JAVA_INTEGRATION.md) explains how to connect a Java backend to the front end, with a tested Spring Boot example in [`java-example/`](java-example/product-service-springboot)

![Orders tab](docs/screenshot-orders.png)

## Architecture

| Part | Folder | Technology | Port | Owns |
|---|---|---|---|---|
| Desktop front end | `frontend-tkinter/` | Python, Tkinter | | Nothing: it only calls the services |
| Product Service | `python-services/product-service/` | Python, Flask | 5001 | Products and stock |
| Order Service | `python-services/order-service/` | Python, Flask | 5002 | Orders |
| Customer Service | `python-services/customer-service/` | Python, Flask | 5003 | Customers |

```
                 Tkinter desktop app
          ┌───────────┼───────────────┐
          ▼           ▼               ▼
  Product :5001 ◀── Order :5002 ──▶ Customer :5003
```

The front end talks to the services **only through their REST/JSON endpoints** (`frontend-tkinter/api_client.py`). A backend written in another language, for example Java, can replace any service as long as it exposes the same endpoints. Point the front end at it with the environment variables `PRODUCT_SERVICE_URL`, `ORDER_SERVICE_URL` and `CUSTOMER_SERVICE_URL`.

**Connecting Java:** follow [`docs/JAVA_INTEGRATION.md`](docs/JAVA_INTEGRATION.md). It lists the exact JSON and error format a Java service must use, shows how to point the front end at it, and includes a Spring Boot Product Service (`java-example/product-service-springboot/`) that passes all the tests together with the Python services.

## Requirements

- Python 3.10 or newer, **with Tkinter**. It is included in the Windows and macOS installers from python.org. On Ubuntu/Debian install it with `sudo apt install python3-tk`.
- `pip install flask requests`

## Run it

**1. Start the three services** (in one terminal):
```bash
./run-services.sh
```
On Windows, start each one in its own terminal instead:
```bash
python python-services/product-service/app.py
```
```bash
python python-services/order-service/app.py
```
```bash
python python-services/customer-service/app.py
```
Or with Docker: `docker compose up --build`

**2. Start the desktop front end** (in another terminal):
```bash
python frontend-tkinter/app.py
```

The window has four tabs:
- **Orders:** place an order, cancel the selected one
- **Products:** list and add products
- **Customers:** list and add customers
- **Services:** health of each microservice (UP/DOWN)

Data refreshes every 5 seconds. If a service is stopped, the window keeps working and shows which service is unreachable.

## Test

With the three services running:
```bash
python tests/smoke_test.py
```
It runs 16 end-to-end checks through the same API client the front end uses: health, creating data, orders across services, error codes (400, 404, 409) and cancellation returning stock.

## API reference

### Product Service (:5001)
| Method | Path | Body | Description |
|---|---|---|---|
| GET | `/health` | | Health check |
| GET | `/api/products` | | List products |
| GET | `/api/products/{id}` | | One product |
| POST | `/api/products` | `{"name":"Mouse","price":12.5,"stock":10}` | Create a product |
| POST | `/api/products/{id}/reserve` | `{"quantity":2}` | Remove stock (`409` if not enough) |
| POST | `/api/products/{id}/release` | `{"quantity":2}` | Return stock |

### Order Service (:5002)
| Method | Path | Body | Description |
|---|---|---|---|
| GET | `/health` | | Health check, plus whether the Product and Customer services are reachable |
| GET | `/api/orders` | | List orders |
| GET | `/api/orders/{id}` | | One order |
| POST | `/api/orders` | `{"customerId":1,"productId":2,"quantity":3}` | Place an order |
| POST | `/api/orders/{id}/cancel` | | Cancel and return the stock |

### Customer Service (:5003)
| Method | Path | Body | Description |
|---|---|---|---|
| GET | `/health` | | Health check |
| GET | `/api/customers` | | List customers |
| GET | `/api/customers/{id}` | | One customer |
| POST | `/api/customers` | `{"name":"Alice","email":"alice@example.com"}` | Create a customer (`409` if the email exists) |

Try it with curl:
```bash
curl -X POST localhost:5002/api/orders -H 'Content-Type: application/json' -d '{"customerId":1,"productId":1,"quantity":2}'
```

## Notes
- Data is kept **in memory**, so restarting a service resets it. A next step would be to give each service its own database (for example SQLite), keeping *database per service*.
- Tkinter cannot run inside the Docker containers, so Docker runs only the services and the desktop app runs on your machine.
