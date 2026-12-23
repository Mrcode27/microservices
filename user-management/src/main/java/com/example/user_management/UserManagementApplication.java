package com.example.user_management;

//import java.util.Scanner;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

//import com.example.user_management.controller.UserController;
//import com.example.user_management.entity.User;


@SpringBootApplication
public class UserManagementApplication {

	public static void main(String[] args) {
		SpringApplication.run(UserManagementApplication.class, args);

		/*Scanner scanner = new Scanner(System.in);
		User user = new User();
		UserController userController = new UserController();

		System.out.println("Enter your name");
		user.setName(scanner.nextLine());

		System.out.println("Enter your email");
		user.setEmail(scanner.nextLine());

		userController.createUser(user);*/
	}

}
