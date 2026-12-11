-- Initial MySQL 8.0 Database Setup for Ration Shop Management System
-- Run this script once in MySQL Workbench, MySQL Shell, or mysql CLI as a privileged user.

CREATE DATABASE IF NOT EXISTS ration_shop_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Optional: Create a dedicated application user instead of using root in .env
-- Replace 'strong_password_here' before running in production or local setup.
-- CREATE USER IF NOT EXISTS 'ration_app'@'localhost' IDENTIFIED BY 'strong_password_here';
-- GRANT ALL PRIVILEGES ON ration_shop_db.* TO 'ration_app'@'localhost';
-- FLUSH PRIVILEGES;
