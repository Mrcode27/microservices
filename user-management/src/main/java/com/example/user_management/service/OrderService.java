package com.example.user_management.service;

import java.util.List;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.example.user_management.dto.OrderRequest;
import com.example.user_management.dto.OrderResponse;
import com.example.user_management.entity.Order;
import com.example.user_management.entity.Product;
import com.example.user_management.entity.User;
import com.example.user_management.repository.OrderRepository;
import com.example.user_management.repository.ProductRepository;
import com.example.user_management.repository.UserRepository;

@Service
public class OrderService {

    @Autowired
    private OrderRepository orderRepository;
    @Autowired
    private ProductRepository productRepository;
    @Autowired
    private UserRepository userRepository;

    @Transactional(readOnly = true)
    public List<OrderResponse> getAllOrders() {
        return orderRepository.findAll().stream().map(OrderResponse::from).toList();
    }

    @Transactional
    public OrderResponse createOrder(OrderRequest request) {
        if (request.customerId() == null || request.productId() == null || request.quantity() < 1) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "customerId, productId and a quantity of at least 1 are required");
        }
        User customer = userRepository.findById(request.customerId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Customer not found"));
        Product product = productRepository.findById(request.productId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Product not found"));

        if (product.getStockQuantity() < request.quantity()) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Not enough stock");
        }
        product.setStockQuantity(product.getStockQuantity() - request.quantity()); // reserve stock
        productRepository.save(product);

        Order order = new Order();
        order.setCustomer(customer);
        order.setProduct(product);
        order.setQuantity(request.quantity());
        order.setTotal(product.getPrice() * request.quantity());
        order.setStatus(Order.Status.CONFIRMED);
        return OrderResponse.from(orderRepository.save(order));
    }

    @Transactional
    public OrderResponse cancelOrder(Long id) {
        Order order = orderRepository.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Order not found"));
        if (order.getStatus() == Order.Status.CANCELLED) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Order already cancelled");
        }
        Product product = order.getProduct();
        product.setStockQuantity(product.getStockQuantity() + order.getQuantity()); // give the stock back
        productRepository.save(product);
        order.setStatus(Order.Status.CANCELLED);
        return OrderResponse.from(orderRepository.save(order));
    }
}
