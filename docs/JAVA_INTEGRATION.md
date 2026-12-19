# Connecting a Java backend to our Tkinter front end

This guide is for the team member writing the **Java** side.

**The short version:** the Tkinter front end does not care which language a service is written in. It only sends HTTP requests and reads JSON. If your Java service has **the same URLs, the same JSON fields and the same status codes** as the Python service it replaces, the front end works with it without any change.

A complete, tested example is in [`java-example/product-service-springboot/`](../java-example/product-service-springboot). It is a Spring Boot version of the Product Service. We ran it in place of the Python Product Service, alongside the Python Order and Customer services, and all 16 checks in `tests/smoke_test.py` passed.

---

## 1. Which service can be in Java?

Any of the three, or all of them:

| Service | Default URL | Front end setting |
|---|---|---|
| Product Service | `http://localhost:5001` | `PRODUCT_SERVICE_URL` |
| Order Service | `http://localhost:5002` | `ORDER_SERVICE_URL` |
| Customer Service | `http://localhost:5003` | `CUSTOMER_SERVICE_URL` |

The settings are read in `frontend-tkinter/api_client.py`.

## 2. Run the Java example

You need **JDK 17+** and **Maven**.

```bash
cd java-example/product-service-springboot
```
```bash
mvn spring-boot:run
```

It starts on port **5001**, the same port as the Python Product Service, so **do not start the Python Product Service at the same time**. Then start the two other Python services and the front end as usual:

```bash
python python-services/order-service/app.py
```
```bash
python python-services/customer-service/app.py
```
```bash
python frontend-tkinter/app.py
```

The *Services* tab shows the Product Service as UP, and every action in the window now goes through Java.

## 3. Running Java on another port or machine

If your Java service runs somewhere else (for example Spring Boot's usual port 8080, or a teammate's computer), tell the front end where it is **before** starting it.

Linux / macOS:
```bash
PRODUCT_SERVICE_URL=http://localhost:8080 python frontend-tkinter/app.py
```

Windows PowerShell:
```powershell
$env:PRODUCT_SERVICE_URL="http://localhost:8080"; python frontend-tkinter/app.py
```

Windows cmd:
```bat
set PRODUCT_SERVICE_URL=http://localhost:8080
python frontend-tkinter/app.py
```

If you replace the Product Service, set the same variable for the **Order Service** too, because it also calls the Product Service:
```bash
PRODUCT_SERVICE_URL=http://localhost:8080 python python-services/order-service/app.py
```

For another computer, use its IP address (for example `http://192.168.1.20:8080`) and make sure its firewall allows the port.

## 4. The rules your Java service must follow

1. **Same paths and methods.** See the API tables in the [README](../README.md#api-reference).
2. **Same JSON field names**, in camelCase, exactly as below.
3. **Every response is JSON**, including errors.
4. **Errors look like `{"error": "a readable message"}`.** The front end shows this message to the user in a pop-up.
5. **Same status codes:** `200` OK, `201` created, `400` bad input, `404` not found, `409` conflict (not enough stock, duplicate email, order already cancelled), `503` a service it depends on is down.
6. **`GET /health` answers `200`** with any JSON. The *Services* tab uses it.
7. **Answer within 3 seconds.** That is the front end's timeout.

> ⚠️ Spring Boot's default error body is `{"timestamp":..., "status":404, "error":"Not Found", ...}`. The front end would then show *"Not Found"* instead of your message. Add an `@ExceptionHandler` that returns `{"error": message}`, as the example's `ProductController` does.

### JSON shapes

**Product**
```json
{"id": 1, "name": "Laptop", "price": 750.0, "stock": 10}
```
- `POST /api/products` body: `{"name": "Mouse", "price": 12.5, "stock": 10}`
- `POST /api/products/{id}/reserve` and `/release` body: `{"quantity": 2}`

**Customer**
```json
{"id": 1, "name": "Alice Martin", "email": "alice@example.com"}
```
- `POST /api/customers` body: `{"name": "Alice", "email": "alice@example.com"}`

**Order**
```json
{
  "id": 1, "customerId": 1, "customerName": "Alice Martin",
  "productId": 1, "productName": "Laptop", "quantity": 2,
  "unitPrice": 750.0, "total": 1500.0,
  "status": "CONFIRMED", "createdAt": "2026-12-19T20:15:00+00:00"
}
```
- `POST /api/orders` body: `{"customerId": 1, "productId": 1, "quantity": 2}`
- `status` is `"CONFIRMED"` or `"CANCELLED"`.

In Java these map naturally to records, for example:
```java
public record Product(int id, String name, double price, int stock) {}
```

## 5. If you write the Order Service in Java

The Order Service has to **call** the two other services. With Spring Boot 3.2+ you can use `RestClient`. This snippet is a starting point; it was not part of our tested example:

```java
RestClient products = RestClient.create("http://localhost:5001");

Product reserved = products.post()
        .uri("/api/products/{id}/reserve", productId)
        .contentType(MediaType.APPLICATION_JSON)
        .body(Map.of("quantity", quantity))
        .retrieve()
        .body(Product.class);
```

If the Product Service answers `404` or `409`, `retrieve()` throws an `HttpClientErrorException`. Catch it and send back the same status with `{"error": ...}`. If it cannot be reached at all, answer `503`. The Order Service's `/health` should also return `"productService": "UP"/"DOWN"` and `"customerService": "UP"/"DOWN"`, because `tests/smoke_test.py` checks them.

## 6. Check your Java service

Start everything, then run:
```bash
python tests/smoke_test.py
```
If you used other ports, set the same `..._SERVICE_URL` variables first. When it prints **ALL TESTS PASSED**, the front end will work with your Java service.

You can also test one endpoint by hand:
```bash
curl -i localhost:5001/api/products/99
```
It should answer `404` with `{"error": "Product 99 not found"}`.
