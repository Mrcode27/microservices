package com.example.user_management.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.example.user_management.entity.Product;

public interface ProductRepository extends JpaRepository<Product, Long> {

}
