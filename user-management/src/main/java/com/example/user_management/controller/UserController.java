package com.example.user_management.controller;

import java.util.List;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.example.user_management.entity.User;
import com.example.user_management.service.UserService;

@RestController 
@RequestMapping("/customers") 
public class UserController { 
    @Autowired 
    private UserService userService; 
    @GetMapping 
    public List<User> getUsers() { 
        return userService.getAllUsers(); 
    }
    
    @PostMapping 
    public User createUser(@RequestBody User user) { 
        return userService.createUser(user); 
    } 

    @DeleteMapping("/{id}")
    public User deleteUser(@PathVariable Long id) {
        return userService.deleteUser(id);
    }

} 