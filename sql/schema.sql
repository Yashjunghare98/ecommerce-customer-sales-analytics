-- ShopInsight schema (PostgreSQL)
-- Re-runnable: drops and recreates all tables. Running it wipes loaded data.

DROP TABLE IF EXISTS order_reviews CASCADE;
DROP TABLE IF EXISTS order_payments CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS sellers CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS geolocation CASCADE;
DROP TABLE IF EXISTS product_category_translation CASCADE;

CREATE TABLE product_category_translation (
    product_category_name         VARCHAR(100) PRIMARY KEY,
    product_category_name_english VARCHAR(100) NOT NULL
);

-- One row per zip prefix (deduplicated, average lat/lng)
CREATE TABLE geolocation (
    zip_code_prefix INTEGER PRIMARY KEY,
    lat             DOUBLE PRECISION,
    lng             DOUBLE PRECISION,
    city            VARCHAR(100),
    state           CHAR(2)
);

CREATE TABLE customers (
    customer_id        CHAR(32) PRIMARY KEY,   -- one per order
    customer_unique_id CHAR(32) NOT NULL,      -- the real person
    zip_code_prefix    INTEGER,
    city               VARCHAR(100),
    state              CHAR(2)
);

CREATE TABLE sellers (
    seller_id       CHAR(32) PRIMARY KEY,
    zip_code_prefix INTEGER,
    city            VARCHAR(100),
    state           CHAR(2)
);

CREATE TABLE products (
    product_id                    CHAR(32) PRIMARY KEY,
    product_category_name         VARCHAR(100),
    product_category_name_english VARCHAR(100),
    product_name_length           INTEGER,
    product_description_length    INTEGER,
    product_photos_qty            INTEGER,
    product_weight_g              NUMERIC,
    product_length_cm             NUMERIC,
    product_height_cm             NUMERIC,
    product_width_cm              NUMERIC
);

CREATE TABLE orders (
    order_id                      CHAR(32) PRIMARY KEY,
    customer_id                   CHAR(32) NOT NULL REFERENCES customers(customer_id),
    order_status                  VARCHAR(20) NOT NULL,
    order_purchase_timestamp      TIMESTAMP NOT NULL,
    order_approved_at             TIMESTAMP,
    order_delivered_carrier_date  TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,
    delivery_days                 NUMERIC(8,2),
    delivery_delay_days           NUMERIC(8,2),
    is_late                       BOOLEAN,
    purchase_month                DATE
);

CREATE TABLE order_items (
    order_id            CHAR(32) NOT NULL REFERENCES orders(order_id),
    order_item_id       INTEGER  NOT NULL,
    product_id          CHAR(32) NOT NULL REFERENCES products(product_id),
    seller_id           CHAR(32) NOT NULL REFERENCES sellers(seller_id),
    shipping_limit_date TIMESTAMP,
    price               NUMERIC(10,2) NOT NULL,
    freight_value       NUMERIC(10,2) NOT NULL,
    item_total          NUMERIC(10,2),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE order_payments (
    order_id             CHAR(32) NOT NULL REFERENCES orders(order_id),
    payment_sequential   INTEGER  NOT NULL,
    payment_type         VARCHAR(20) NOT NULL,
    payment_installments INTEGER,
    payment_value        NUMERIC(10,2) NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE order_reviews (
    review_id               CHAR(32) NOT NULL,
    order_id                CHAR(32) NOT NULL REFERENCES orders(order_id),
    review_score            SMALLINT NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP,
    PRIMARY KEY (review_id, order_id)
);

-- Indexes for the analytics queries
CREATE INDEX idx_customers_unique   ON customers(customer_unique_id);
CREATE INDEX idx_customers_state    ON customers(state);
CREATE INDEX idx_orders_customer    ON orders(customer_id);
CREATE INDEX idx_orders_purchase    ON orders(order_purchase_timestamp);
CREATE INDEX idx_orders_status      ON orders(order_status);
CREATE INDEX idx_items_product      ON order_items(product_id);
CREATE INDEX idx_items_seller       ON order_items(seller_id);
CREATE INDEX idx_reviews_order      ON order_reviews(order_id);