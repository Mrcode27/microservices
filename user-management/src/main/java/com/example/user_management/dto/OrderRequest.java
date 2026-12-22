package com.example.user_management.dto;

/** Body sent by the Tkinter client: {"customerId": 1, "productId": 2, "quantity": 3} */
public record OrderRequest(Long customerId, Long productId, int quantity) {
}
