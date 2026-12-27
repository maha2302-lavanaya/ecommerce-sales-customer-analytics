-- E-Commerce Sales and Customer Intelligence Analytics: MySQL 8.0+ schema
-- Design notes (verified on the data):
--   * product_id appears under all 8 category codes and with many prices, so products have no category FK.
--   * customers vary in location and user_type across sessions, so those stay on sessions.
CREATE DATABASE IF NOT EXISTS ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ecommerce_db;

DROP VIEW IF EXISTS monthly_revenue;
DROP VIEW IF EXISTS customer_summary;
DROP VIEW IF EXISTS orders;
DROP TABLE IF EXISTS sessions;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS payment_methods;
DROP TABLE IF EXISTS locations;

CREATE TABLE customers (
    customer_id INT NOT NULL PRIMARY KEY
) ENGINE=InnoDB;

CREATE TABLE products (
    product_id INT NOT NULL PRIMARY KEY
) ENGINE=InnoDB;

CREATE TABLE categories (
    category_code  TINYINT NOT NULL PRIMARY KEY,
    category_label VARCHAR(30) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE payment_methods (
    payment_code  TINYINT NOT NULL PRIMARY KEY,
    payment_label VARCHAR(30) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE locations (
    location_code  SMALLINT NOT NULL PRIMARY KEY,
    location_label VARCHAR(30) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE sessions (
    session_id              INT NOT NULL PRIMARY KEY,
    customer_id             INT NOT NULL,
    visit_date              DATE NOT NULL,
    device_type             TINYINT NOT NULL,
    user_type               TINYINT NOT NULL,
    marketing_channel       TINYINT NOT NULL,
    product_id              INT NOT NULL,
    category_code           TINYINT NOT NULL,
    location_code           SMALLINT NOT NULL,
    payment_code            TINYINT NOT NULL,
    unit_price              DECIMAL(10,2) NOT NULL,
    quantity                TINYINT NOT NULL,
    discount_percent        TINYINT NOT NULL,
    discount_amount         DECIMAL(10,2) NOT NULL,
    revenue                 DECIMAL(12,2) NOT NULL,
    pages_viewed            SMALLINT NOT NULL,
    time_on_site_sec        INT NOT NULL,
    added_to_cart           TINYINT NOT NULL,
    purchased               TINYINT NOT NULL,
    cart_abandoned          TINYINT NOT NULL,
    rating                  TINYINT NOT NULL,
    review_text             TINYINT NOT NULL,
    review_helpful_votes    SMALLINT NOT NULL,
    visit_season            TINYINT NOT NULL,
    session_duration_bucket VARCHAR(20) NOT NULL,
    revenue_normalized      DECIMAL(12,9) NOT NULL,
    CONSTRAINT chk_purchased CHECK (purchased IN (0, 1)),
    CONSTRAINT chk_cart CHECK (added_to_cart IN (0, 1)),
    CONSTRAINT fk_sess_customer FOREIGN KEY (customer_id)   REFERENCES customers (customer_id),
    CONSTRAINT fk_sess_product  FOREIGN KEY (product_id)    REFERENCES products (product_id),
    CONSTRAINT fk_sess_category FOREIGN KEY (category_code) REFERENCES categories (category_code),
    CONSTRAINT fk_sess_payment  FOREIGN KEY (payment_code)  REFERENCES payment_methods (payment_code),
    CONSTRAINT fk_sess_location FOREIGN KEY (location_code) REFERENCES locations (location_code),
    INDEX idx_sess_customer (customer_id),
    INDEX idx_sess_date (visit_date),
    INDEX idx_sess_purchased (purchased)
) ENGINE=InnoDB;
