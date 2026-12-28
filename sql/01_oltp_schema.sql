-- MySQL Workbench Forward Engineering

SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0;
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;
SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- -----------------------------------------------------
-- Schema novamart_oltp
-- -----------------------------------------------------

-- -----------------------------------------------------
-- Schema novamart_oltp
-- -----------------------------------------------------
CREATE SCHEMA IF NOT EXISTS `novamart_oltp` DEFAULT CHARACTER SET utf8 ;
USE `novamart_oltp` ;

-- -----------------------------------------------------
-- Table `novamart_oltp`.`categories`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS `novamart_oltp`.`categories` (
  `category_id` INT NOT NULL AUTO_INCREMENT,
  `category_name` VARCHAR(100) NOT NULL,
  `description` VARCHAR(255) NULL,
  PRIMARY KEY (`category_id`),
  UNIQUE INDEX `category_name_UNIQUE` (`category_name` ASC) VISIBLE)
ENGINE = InnoDB;


-- -----------------------------------------------------
-- Table `novamart_oltp`.`products`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS `novamart_oltp`.`products` (
  `product_id` INT NOT NULL AUTO_INCREMENT,
  `category_id` INT NOT NULL,
  `product_name` VARCHAR(150) NOT NULL,
  `unit_price` DECIMAL(10,2) NOT NULL,
  `sku` VARCHAR(50) NOT NULL,
  PRIMARY KEY (`product_id`),
  UNIQUE INDEX `sku_UNIQUE` (`sku` ASC) VISIBLE,
  INDEX `fk_products_category_idx` (`category_id` ASC) VISIBLE,
  CONSTRAINT `fk_products_category`
    FOREIGN KEY (`category_id`)
    REFERENCES `novamart_oltp`.`categories` (`category_id`)
    ON DELETE RESTRICT
    ON UPDATE RESTRICT)
ENGINE = InnoDB;


-- -----------------------------------------------------
-- Table `novamart_oltp`.`stores`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS `novamart_oltp`.`stores` (
  `store_id` INT NOT NULL AUTO_INCREMENT,
  `store_name` VARCHAR(100) NOT NULL,
  `city` VARCHAR(100) NOT NULL,
  `region` ENUM('North', 'South', 'East', 'West') NOT NULL,
  `manager_name` VARCHAR(100) NOT NULL,
  `store_type` ENUM('Flagship', 'Express', 'Online') NOT NULL,
  PRIMARY KEY (`store_id`))
ENGINE = InnoDB;


-- -----------------------------------------------------
-- Table `novamart_oltp`.`customers`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS `novamart_oltp`.`customers` (
  `customer_id` INT NOT NULL AUTO_INCREMENT,
  `full_name` VARCHAR(150) NOT NULL,
  `email` VARCHAR(255) NULL,
  `city` VARCHAR(100) NOT NULL,
  `address` VARCHAR(255) NOT NULL,
  `loyalty_tier` ENUM('Standard', 'Silver', 'Gold') NOT NULL,
  `signup_date` DATE NOT NULL,
  PRIMARY KEY (`customer_id`))
ENGINE = InnoDB;


-- -----------------------------------------------------
-- Table `novamart_oltp`.`orders`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS `novamart_oltp`.`orders` (
  `order_id` INT NOT NULL AUTO_INCREMENT,
  `customer_id` INT NOT NULL,
  `store_id` INT NOT NULL,
  `order_date` DATETIME NOT NULL,
  PRIMARY KEY (`order_id`),
  INDEX `fk_orders_customer_idx` (`customer_id` ASC) VISIBLE,
  INDEX `fk_orders_store_idx` (`store_id` ASC) VISIBLE,
  CONSTRAINT `fk_orders_customer`
    FOREIGN KEY (`customer_id`)
    REFERENCES `novamart_oltp`.`customers` (`customer_id`)
    ON DELETE RESTRICT
    ON UPDATE RESTRICT,
  CONSTRAINT `fk_orders_store`
    FOREIGN KEY (`store_id`)
    REFERENCES `novamart_oltp`.`stores` (`store_id`)
    ON DELETE RESTRICT
    ON UPDATE RESTRICT)
ENGINE = InnoDB;


-- -----------------------------------------------------
-- Table `novamart_oltp`.`order_items`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS `novamart_oltp`.`order_items` (
  `order_item_id` INT NOT NULL AUTO_INCREMENT,
  `order_id` INT NOT NULL,
  `product_id` INT NOT NULL,
  `quantity` INT NOT NULL,
  `unit_price` DECIMAL(10,2) NOT NULL,
  `discount_amount` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  PRIMARY KEY (`order_item_id`),
  INDEX `fk_items_order_idx` (`order_id` ASC) VISIBLE,
  INDEX `fk_items_product_idx` (`product_id` ASC) VISIBLE,
  CONSTRAINT `fk_items_order`
    FOREIGN KEY (`order_id`)
    REFERENCES `novamart_oltp`.`orders` (`order_id`)
    ON DELETE RESTRICT
    ON UPDATE RESTRICT,
  CONSTRAINT `fk_items_product`
    FOREIGN KEY (`product_id`)
    REFERENCES `novamart_oltp`.`products` (`product_id`)
    ON DELETE RESTRICT
    ON UPDATE RESTRICT)
ENGINE = InnoDB;


SET SQL_MODE=@OLD_SQL_MODE;
SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS;

ALTER TABLE products
ADD CONSTRAINT chk_product_price
CHECK (unit_price > 0);

ALTER TABLE order_items
ADD CONSTRAINT chk_quantity
CHECK (quantity > 0);

ALTER TABLE order_items
ADD CONSTRAINT chk_item_price
CHECK (unit_price > 0);