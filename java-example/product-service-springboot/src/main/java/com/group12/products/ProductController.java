package com.group12.products;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * Same endpoints, same JSON and same status codes as
 * python-services/product-service/app.py, so the Tkinter front end and the
 * Python Order Service work with it unchanged.
 */
@RestController
public class ProductController {

    /** JSON: {"id":1,"name":"Laptop","price":750.0,"stock":10} */
    public record Product(int id, String name, double price, int stock) {}

    /** Body of POST /api/products */
    public record NewProduct(String name, Double price, Integer stock) {}

    /** Body of POST /api/products/{id}/reserve and /release: {"quantity":2} */
    public record QuantityRequest(Integer quantity) {}

    /** Any error becomes {"error": "..."} with the right HTTP status. */
    public static class ApiException extends RuntimeException {
        final HttpStatus status;

        ApiException(HttpStatus status, String message) {
            super(message);
            this.status = status;
        }
    }

    private final Map<Integer, Product> products = new TreeMap<>();
    private int nextId = 4;

    public ProductController() {
        products.put(1, new Product(1, "Laptop", 750.00, 10));
        products.put(2, new Product(2, "Smartphone", 320.50, 25));
        products.put(3, new Product(3, "Headphones", 45.99, 50));
    }

    @GetMapping("/health")
    public Map<String, String> health() {
        return Map.of("service", "product-service", "status", "UP", "language", "Java");
    }

    @GetMapping("/api/products")
    public synchronized List<Product> list() {
        return new ArrayList<>(products.values());
    }

    @GetMapping("/api/products/{id}")
    public synchronized Product get(@PathVariable int id) {
        return find(id);
    }

    @PostMapping("/api/products")
    @ResponseStatus(HttpStatus.CREATED)
    public synchronized Product create(@RequestBody NewProduct body) {
        String name = body.name() == null ? "" : body.name().trim();
        int stock = body.stock() == null ? 0 : body.stock();
        if (name.isEmpty() || body.price() == null || body.price() < 0 || stock < 0) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "'name' is required; price and stock must be >= 0");
        }
        double price = Math.round(body.price() * 100.0) / 100.0;
        Product product = new Product(nextId++, name, price, stock);
        products.put(product.id(), product);
        return product;
    }

    /** Called by the Order Service: take stock out, 409 if there is not enough. */
    @PostMapping("/api/products/{id}/reserve")
    public synchronized Product reserve(@PathVariable int id, @RequestBody QuantityRequest body) {
        int quantity = positive(body);
        Product p = find(id);
        if (p.stock() < quantity) {
            throw new ApiException(HttpStatus.CONFLICT,
                    "Not enough stock for '" + p.name() + "' (available: " + p.stock() + ")");
        }
        Product updated = new Product(p.id(), p.name(), p.price(), p.stock() - quantity);
        products.put(id, updated);
        return updated;
    }

    /** Called by the Order Service when an order is cancelled: put stock back. */
    @PostMapping("/api/products/{id}/release")
    public synchronized Product release(@PathVariable int id, @RequestBody QuantityRequest body) {
        int quantity = positive(body);
        Product p = find(id);
        Product updated = new Product(p.id(), p.name(), p.price(), p.stock() + quantity);
        products.put(id, updated);
        return updated;
    }

    // ----- helpers and error handling -----

    private Product find(int id) {
        Product p = products.get(id);
        if (p == null) throw new ApiException(HttpStatus.NOT_FOUND, "Product " + id + " not found");
        return p;
    }

    private static int positive(QuantityRequest body) {
        if (body == null || body.quantity() == null || body.quantity() < 1) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "'quantity' must be a positive integer");
        }
        return body.quantity();
    }

    @ExceptionHandler(ApiException.class)
    public ResponseEntity<Map<String, String>> onApiError(ApiException e) {
        return ResponseEntity.status(e.status).body(Map.of("error", e.getMessage()));
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<Map<String, String>> onBadJson(HttpMessageNotReadableException e) {
        return ResponseEntity.badRequest().body(Map.of("error", "Body must be valid JSON"));
    }
}
