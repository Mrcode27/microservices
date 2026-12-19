# Microservices – Exposé

**Group 12 · Advanced Software Engineering**
*Topic: Describe and develop microservices in Python and Java*

---

## 1. What are microservices?

**Microservices** (or the *microservice architecture*) is a way of building an application as a **collection of small, independent services**. Each service:

- does **one business job** (for example products, orders, payments or users),
- **runs in its own process** and can be deployed on its own,
- **owns its own data** (no other service reads its database directly),
- talks to the other services over the network through a **well-defined API**, usually HTTP/REST with JSON, gRPC, or messages on a queue.

Martin Fowler and James Lewis, who made the term popular in 2014, describe it as *"an approach to developing a single application as a suite of small services, each running in its own process and communicating with lightweight mechanisms, often an HTTP resource API."*

### The opposite: the monolith

A **monolithic** application is built, tested and deployed as **one single unit**. All features share one codebase, one process and usually one database.

| | Monolith | Microservices |
|---|---|---|
| Codebase | One large codebase | Several small codebases |
| Deployment | Everything is redeployed together | Each service is deployed on its own |
| Scaling | Scale the whole application | Scale only the service under load |
| Technology | One language / framework | Each service can use a different one (**polyglot**) |
| Data | One shared database | One database per service |
| Failure | One bug can take down everything | A failure can be isolated to one service |
| Complexity | Simple to start, hard to grow | More complex infrastructure from the start |
| Team organisation | Many teams in one codebase | One small team owns one or more services |

---

## 2. Key characteristics

1. **Single responsibility.** Each service is built around one *business capability* (Domain-Driven Design calls this a *bounded context*).
2. **Independent deployment.** A team can release a new version of its service without coordinating a "big release" with everyone else.
3. **Decentralised data.** Each service has its own database or storage (*database per service*).
4. **Communication through APIs.** Services know each other only through their public contracts (REST endpoints, events), never through shared code or tables.
5. **Technology freedom.** You can write one service in Python and another in Java. Our services are all in Python, but because they only talk through HTTP + JSON, any of them could be rewritten in Java without changing the others.
6. **Designed for failure.** The network can fail, so services use timeouts, retries, circuit breakers and health checks.
7. **Automation.** CI/CD pipelines, containers (Docker) and orchestration (Kubernetes) are close to mandatory.

---

## 3. Advantages and uses

**Why companies use them:**

- **Scalability.** During a sale, an online shop can run 20 copies of the *order* service and only 2 copies of the *user-profile* service.
- **Faster delivery.** Small teams ship independently, many times a day.
- **Resilience.** If the recommendations service crashes, customers can still buy products.
- **Right tool for the job.** Python for data or AI services, Java for heavy transactional business logic, Go or Node.js for high-I/O gateways.
- **Easier to understand.** A new developer only needs to learn one small service.

**Typical uses:**

| Domain | Example |
|---|---|
| E-commerce | Catalogue, cart, orders, payment and shipping as separate services (Amazon, Zalando) |
| Streaming | Netflix runs hundreds of microservices (user profiles, recommendations, playback, billing) |
| Ride sharing | Uber split its monolith into trip, pricing, driver-matching and payment services |
| Banking / fintech | Accounts, transfers, fraud detection and notifications are isolated for security and compliance |
| SaaS platforms | Authentication, billing, reporting and notifications shared across products |

---

## 4. Challenges and disadvantages

Microservices are **not free**. They trade *code* complexity for *distributed-system* complexity:

- **Network calls** are slower and less reliable than function calls.
- **Data consistency.** There is no single database transaction across services, so patterns like **Saga** and **compensating actions** are needed. (Our *cancel order* feature is an example: the Order Service asks the Product Service to give the stock back.)
- **Testing** needs integration and end-to-end tests across services.
- **Operations.** Many services means many deployments, logs and monitors. You need centralised logging, tracing and monitoring.
- **Versioning APIs.** Changing an endpoint can break other teams.

> **Rule of thumb:** start with a well-structured monolith, and split it into microservices when team size, scaling needs or release speed actually require it.

---

## 5. Important patterns

| Pattern | Purpose |
|---|---|
| **API Gateway / Backend-for-Frontend** | One entry point for clients, which routes requests to the right services. In our project the Tkinter desktop client calls each service directly; a gateway would be the next step. |
| **Service discovery** | Services find each other by name (Kubernetes DNS, Eureka, Consul). In our project Docker Compose provides this (`http://product-service:5001`). |
| **Database per service** | Each service owns its data. |
| **Health checks** | `/health` endpoints, so orchestrators can restart failing services. |
| **Circuit breaker / timeouts** | Stop calling a service that keeps failing (Resilience4j in Java, `tenacity`/`pybreaker` in Python). |
| **Saga / compensation** | Keep data consistent across services without distributed transactions. |
| **Event-driven communication** | Services publish events (Kafka, RabbitMQ) instead of calling each other directly. |
| **Containerisation** | Each service ships as a Docker image. |

---

## 6. Communication styles

- **Synchronous (request/response):** REST over HTTP with JSON, or gRPC. It is simple and easy to debug, and the caller waits for the answer. *This is what our project uses.*
- **Asynchronous (messaging):** a service publishes a message to a broker (Kafka, RabbitMQ) and others react to it later. This decouples services better, but it is harder to trace.

Because the contract is **HTTP + JSON**, the language behind each service does not matter. A Java service can call a Python service as easily as another Java service.

---

## 7. Microservices in Python and Java

| | Python | Java |
|---|---|---|
| Popular frameworks | **Flask**, **FastAPI**, Django REST Framework | **Spring Boot**, Quarkus, Micronaut, Jakarta EE |
| Strengths | Fast to write, great for data, ML and prototypes | Performance, strong typing, mature enterprise ecosystem |
| HTTP client | `requests`, `httpx` | `java.net.http.HttpClient`, Spring `RestClient`/`WebClient` |
| Typical use | Front ends, data and AI services, scripting | Core business, transactional and high-load services |

We built all our services in **Python with Flask**, because it is short and readable. A Java version of any service would use **Spring Boot**, for example:

```java
@RestController
@RequestMapping("/api/products")
public class ProductController {
    @GetMapping("/{id}")
    public Product get(@PathVariable int id) { return repository.findById(id); }
}
```

The endpoint (`GET /api/products/{id}`) and the JSON would be the same, so our Tkinter front end would work with it unchanged.

---

## 8. Our implementation

We built a small **online shop**: **three Python microservices** and a **Tkinter desktop front end**.

```
             ┌──────────────────────────────────┐
             │  Desktop front end (Tkinter)      │   no data of its own
             └─────┬───────────┬───────────┬────┘
          REST/JSON│           │           │REST/JSON
                   ▼           ▼           ▼
   ┌──────────────────┐ ┌──────────────┐ ┌──────────────────┐
   │ Product Service  │ │ Order Service│ │ Customer Service │
   │ :5001            │◀│ :5002        │▶│ :5003            │
   │ products, stock  │ │ orders       │ │ customers        │
   └──────────────────┘ └──────────────┘ └──────────────────┘
        The Order Service calls the two others to check the
        customer, reserve stock and get the price.
```

| Part | Technology | Port | Responsibility | Main endpoints |
|---|---|---|---|---|
| **Desktop front end** | Python, Tkinter | | Windows, tables and forms; calls the services | |
| **Product Service** | Python, Flask | 5001 | Catalogue and stock | `GET/POST /api/products`, `GET /api/products/{id}`, `POST /api/products/{id}/reserve`, `POST /api/products/{id}/release`, `GET /health` |
| **Order Service** | Python, Flask | 5002 | Orders | `GET/POST /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/{id}/cancel`, `GET /health` |
| **Customer Service** | Python, Flask | 5003 | Customers | `GET/POST /api/customers`, `GET /api/customers/{id}`, `GET /health` |

**Why Tkinter for the front end?** Tkinter comes with Python, so there is nothing extra to install. A desktop client is also a clear way to show that the front end is just *another client* of the services' APIs: it holds no data and contains no business rules.

**Flow of "place an order":**

1. The user picks a customer, a product and a quantity in the **Tkinter** window and clicks *Place order*.
2. The window sends `POST /api/orders` to the **Order Service** (in a background thread, so the window never freezes).
3. The Order Service calls `GET /api/customers/{id}` on the **Customer Service** to check the customer.
4. It then calls `POST /api/products/{id}/reserve` on the **Product Service**, which checks and reduces the stock atomically and returns the price.
5. The Order Service computes the total, saves the order in **its own** store and answers `201 Created`.
6. The window refreshes its tables and shows the confirmation in the status bar.

If the stock is too low, the Product Service answers `409 Conflict` and the Order Service passes it on. If a service is down, the others keep working: the window shows *"Not reachable: Customer Service"* instead of crashing. Both are examples of **failure isolation**.

**Microservice principles shown in the project:** single responsibility, database per service, REST/JSON contracts, health checks (the *Services* tab), timeouts, a compensating action (cancel → release stock), independent deployment (one Dockerfile per service), and service discovery through Docker Compose.

---

## 9. Conclusion

Microservices split a large application into small, autonomous services that communicate through APIs. They give **scalability, independent deployment, resilience and technology freedom**. In return they bring **distributed-system complexity** in data consistency, testing and operations. Our project shows three independent Python services working together through simple REST/JSON endpoints, used by a Tkinter desktop front end. Because the contract is HTTP + JSON, any service could be replaced by a Java (Spring Boot) one without changing the rest.

---

## References

- Lewis, J. & Fowler, M. (2014). *Microservices: a definition of this new architectural term.* martinfowler.com/articles/microservices.html
- Newman, S. (2021). *Building Microservices*, 2nd ed. O'Reilly.
- Richardson, C. (2018). *Microservices Patterns.* Manning. See also microservices.io
- Evans, E. (2003). *Domain-Driven Design.* Addison-Wesley.
- Flask documentation: flask.palletsprojects.com · Spring Boot documentation: spring.io/projects/spring-boot
