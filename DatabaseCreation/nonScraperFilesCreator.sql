--Run this AFTER the scraper to implement all the additional tables
----needed for the app.

CREATE TABLE IF NOT EXISTS `app_users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `admin` tinyint(1) DEFAULT '0',
  `banned` tinyint(1) NOT NULL DEFAULT '0',
  `session_version` int DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `builds` (
  `build_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `build_name` varchar(100) NOT NULL,
  `case_id` int DEFAULT NULL,
  `cpucooler_id` int DEFAULT NULL,
  `cpu_id` int DEFAULT NULL,
  `gpu_id` int DEFAULT NULL,
  `motherboard_id` int DEFAULT NULL,
  `powersupply_id` int DEFAULT NULL,
  `memory_id` json DEFAULT NULL,
  `internalharddrive_id` json DEFAULT NULL,
  `case_fan_id` json DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `build_number` int DEFAULT NULL,
  PRIMARY KEY (`build_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `builds_backup` (
  `build_id` int NOT NULL DEFAULT '0',
  `user_id` int NOT NULL,
  `build_name` varchar(100) NOT NULL,
  `case_fan_id` int DEFAULT NULL,
  `case_id` int DEFAULT NULL,
  `cpucooler_id` int DEFAULT NULL,
  `cpu_id` int DEFAULT NULL,
  `gpu_id` int DEFAULT NULL,
  `internalharddrive_id` int DEFAULT NULL,
  `memory_id` int DEFAULT NULL,
  `motherboard_id` int DEFAULT NULL,
  `powersupply_id` int DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `build_number` int DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `feed_posts` (
  `post_id` int NOT NULL AUTO_INCREMENT,
  `build_id` int NOT NULL,
  `user_id` int NOT NULL,
  `caption` varchar(100) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`post_id`),
  KEY `build_id` (`build_id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `feed_posts_ibfk_1` FOREIGN KEY (`build_id`) REFERENCES `builds` (`build_id`) ON DELETE CASCADE,
  CONSTRAINT `feed_posts_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `app_users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `comments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `post_id` int NOT NULL,
  `user_id` int NOT NULL,
  `comment_text` text NOT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `post_id` (`post_id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `comments_ibfk_1` FOREIGN KEY (`post_id`) REFERENCES `feed_posts` (`post_id`) ON DELETE CASCADE,
  CONSTRAINT `comments_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `app_users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `likes` (
  `like_id` int NOT NULL AUTO_INCREMENT,
  `post_id` int NOT NULL,
  `user_id` int NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`like_id`),
  UNIQUE KEY `unique_like` (`post_id`,`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_case_fans` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `size` int DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `color` varchar(30) DEFAULT NULL,
  `rpm_min` int DEFAULT NULL,
  `rpm_max` int DEFAULT NULL,
  `airflow_min` decimal(6,2) DEFAULT NULL,
  `airflow_max` decimal(6,2) DEFAULT NULL,
  `noise_min` decimal(5,2) DEFAULT NULL,
  `noise_max` decimal(5,2) DEFAULT NULL,
  `pwm` tinyint(1) DEFAULT NULL,
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_cases` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `type` varchar(50) DEFAULT NULL,
  `color` varchar(30) DEFAULT NULL,
  `psu` varchar(50) DEFAULT NULL,
  `side_panel` varchar(50) DEFAULT NULL,
  `external_volume` decimal(6,2) DEFAULT NULL,
  `internal_35_bays` int DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_cpucoolers` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `rpm_min` int DEFAULT NULL,
  `rpm_max` int DEFAULT NULL,
  `noise_level` decimal(5,2) DEFAULT NULL,
  `color` varchar(30) DEFAULT NULL,
  `size` int DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_cpus` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `core_count` int DEFAULT NULL,
  `core_clock` decimal(4,2) DEFAULT NULL,
  `boost_clock` decimal(4,2) DEFAULT NULL,
  `microarchitecture` varchar(50) DEFAULT NULL,
  `tdp` int DEFAULT NULL,
  `graphics` varchar(50) DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_gpus` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `chipset` varchar(50) DEFAULT NULL,
  `memory` int DEFAULT NULL,
  `core_clock` decimal(8,2) DEFAULT NULL,
  `boost_clock` decimal(8,2) DEFAULT NULL,
  `color` varchar(30) DEFAULT NULL,
  `length` int DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_internalharddrives` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `capacity` int DEFAULT NULL,
  `price_per_gb` decimal(6,3) DEFAULT NULL,
  `type` varchar(20) DEFAULT NULL,
  `cache` int DEFAULT NULL,
  `form_factor` varchar(20) DEFAULT NULL,
  `interface` varchar(50) DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_memory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `speed_type` int DEFAULT NULL,
  `speed_value` int DEFAULT NULL,
  `modules_count` int DEFAULT NULL,
  `modules_size` int DEFAULT NULL,
  `price_per_gb` decimal(6,3) DEFAULT NULL,
  `color` varchar(30) DEFAULT NULL,
  `first_word_latency` decimal(5,2) DEFAULT NULL,
  `cas_latency` int DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_motherboards` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `socket` varchar(20) DEFAULT NULL,
  `form_factor` varchar(20) DEFAULT NULL,
  `max_memory` int DEFAULT NULL,
  `memory_slots` int DEFAULT NULL,
  `color` varchar(50) DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `pending_powersupplies` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `type` varchar(20) DEFAULT NULL,
  `efficiency` varchar(20) DEFAULT NULL,
  `wattage` int DEFAULT NULL,
  `modular` varchar(20) DEFAULT NULL,
  `color` varchar(30) DEFAULT NULL,
  `status` enum('approved','denied','pending') DEFAULT 'pending',
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
