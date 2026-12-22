package com.example.user_management.dto;

import com.example.user_management.entity.Order;
import com.example.user_management.entity.Product;
import com.example.user_management.entity.User;

/** Flat JSON the Tkinter client reads (no lazy Hibernate objects inside). */
public record OrderResponse(
        Long id,
        Long customerId,
        String customerName,
        Long productId,
        String productName,
        int quantity,
        double unitPrice,
        double total,
        String status) {

    // Call this inside a transaction: customer and product are loaded lazily.
    public static OrderResponse from(Order order) {
        User customer = order.getCustomer();
        Product product = order.getProduct();
        double unitPrice = order.getQuantity() > 0 ? order.getTotal() / order.getQuantity() : 0;
        return new OrderResponse(
                order.getId(),
                customer.getC_id(),
                customer.getName(),
                product.getP_id(),
                product.getName(),
                order.getQuantity(),
                unitPrice,
                order.getTotal(),
                order.getStatus().name());
    }
}
