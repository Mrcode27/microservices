package com.example.user_management.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.example.user_management.entity.Order;

public interface OrderRepository extends JpaRepository<Order, Long> {

}
