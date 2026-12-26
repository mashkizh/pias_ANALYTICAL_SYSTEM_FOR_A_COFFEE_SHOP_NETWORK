CREATE SCHEMA IF NOT EXISTS operational;
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS operational.cafes (
    cafe_id SERIAL PRIMARY KEY,
    cafe_name VARCHAR(120) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address VARCHAR(200) NOT NULL,
    opening_date DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS operational.employees (
    employee_id SERIAL PRIMARY KEY,
    cafe_id INT NOT NULL REFERENCES operational.cafes(cafe_id),
    full_name VARCHAR(140) NOT NULL,
    position VARCHAR(60) NOT NULL,
    hire_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS operational.customers (
    customer_id SERIAL PRIMARY KEY,
    full_name VARCHAR(140),
    email VARCHAR(160) UNIQUE,
    phone VARCHAR(30),
    birth_date DATE,
    registration_date DATE NOT NULL DEFAULT CURRENT_DATE,
    loyalty_level VARCHAR(30) NOT NULL DEFAULT 'Стандарт'
);

CREATE TABLE IF NOT EXISTS operational.suppliers (
    supplier_id SERIAL PRIMARY KEY,
    supplier_name VARCHAR(140) NOT NULL,
    contact_phone VARCHAR(30),
    city VARCHAR(80) NOT NULL
);

CREATE TABLE IF NOT EXISTS operational.product_categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(80) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS operational.products (
    product_id SERIAL PRIMARY KEY,
    category_id INT NOT NULL REFERENCES operational.product_categories(category_id),
    product_name VARCHAR(120) NOT NULL,
    size_label VARCHAR(30),
    sale_price NUMERIC(10,2) NOT NULL CHECK (sale_price >= 0),
    is_seasonal BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS operational.ingredients (
    ingredient_id SERIAL PRIMARY KEY,
    ingredient_name VARCHAR(120) NOT NULL UNIQUE,
    unit VARCHAR(20) NOT NULL,
    min_stock NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (min_stock >= 0)
);

CREATE TABLE IF NOT EXISTS operational.product_recipes (
    product_id INT NOT NULL REFERENCES operational.products(product_id) ON DELETE CASCADE,
    ingredient_id INT NOT NULL REFERENCES operational.ingredients(ingredient_id),
    quantity_required NUMERIC(12,3) NOT NULL CHECK (quantity_required > 0),
    PRIMARY KEY (product_id, ingredient_id)
);

CREATE TABLE IF NOT EXISTS operational.orders (
    order_id BIGSERIAL PRIMARY KEY,
    cafe_id INT NOT NULL REFERENCES operational.cafes(cafe_id),
    customer_id INT REFERENCES operational.customers(customer_id),
    employee_id INT REFERENCES operational.employees(employee_id),
    order_datetime TIMESTAMP NOT NULL,
    order_channel VARCHAR(30) NOT NULL DEFAULT 'Касса',
    payment_method VARCHAR(30) NOT NULL DEFAULT 'Карта',
    order_status VARCHAR(20) NOT NULL DEFAULT 'Оплачен',
    CHECK (order_status IN ('Оплачен','Отменён','Возврат'))
);

CREATE TABLE IF NOT EXISTS operational.order_items (
    order_item_id BIGSERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES operational.orders(order_id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES operational.products(product_id),
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    discount NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (discount >= 0)
);

CREATE TABLE IF NOT EXISTS operational.inventory (
    cafe_id INT NOT NULL REFERENCES operational.cafes(cafe_id),
    ingredient_id INT NOT NULL REFERENCES operational.ingredients(ingredient_id),
    quantity_on_hand NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (cafe_id, ingredient_id)
);

CREATE TABLE IF NOT EXISTS operational.inventory_movements (
    movement_id BIGSERIAL PRIMARY KEY,
    cafe_id INT NOT NULL REFERENCES operational.cafes(cafe_id),
    ingredient_id INT NOT NULL REFERENCES operational.ingredients(ingredient_id),
    movement_datetime TIMESTAMP NOT NULL,
    movement_type VARCHAR(20) NOT NULL,
    quantity NUMERIC(12,3) NOT NULL CHECK (quantity > 0),
    comment TEXT
);

CREATE TABLE IF NOT EXISTS operational.purchases (
    purchase_id BIGSERIAL PRIMARY KEY,
    cafe_id INT NOT NULL REFERENCES operational.cafes(cafe_id),
    supplier_id INT NOT NULL REFERENCES operational.suppliers(supplier_id),
    purchase_date DATE NOT NULL,
    purchase_status VARCHAR(30) NOT NULL DEFAULT 'Получен'
);

CREATE TABLE IF NOT EXISTS operational.purchase_items (
    purchase_item_id BIGSERIAL PRIMARY KEY,
    purchase_id BIGINT NOT NULL REFERENCES operational.purchases(purchase_id) ON DELETE CASCADE,
    ingredient_id INT NOT NULL REFERENCES operational.ingredients(ingredient_id),
    quantity NUMERIC(12,3) NOT NULL CHECK (quantity > 0),
    unit_cost NUMERIC(10,2) NOT NULL CHECK (unit_cost >= 0)
);

CREATE TABLE IF NOT EXISTS operational.writeoffs (
    writeoff_id BIGSERIAL PRIMARY KEY,
    cafe_id INT NOT NULL REFERENCES operational.cafes(cafe_id),
    ingredient_id INT NOT NULL REFERENCES operational.ingredients(ingredient_id),
    writeoff_datetime TIMESTAMP NOT NULL,
    quantity NUMERIC(12,3) NOT NULL CHECK (quantity > 0),
    reason VARCHAR(120) NOT NULL
);

-- Звёздная схема аналитического контура
CREATE TABLE IF NOT EXISTS analytics.dim_date (
    date_key INT PRIMARY KEY,
    calendar_date DATE NOT NULL UNIQUE,
    day_num INT NOT NULL,
    month_num INT NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter_num INT NOT NULL,
    year_num INT NOT NULL,
    season VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_cafe (
    cafe_key SERIAL PRIMARY KEY,
    source_cafe_id INT NOT NULL UNIQUE,
    cafe_name VARCHAR(120) NOT NULL,
    city VARCHAR(80) NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_product (
    product_key SERIAL PRIMARY KEY,
    source_product_id INT NOT NULL UNIQUE,
    product_name VARCHAR(120) NOT NULL,
    category_name VARCHAR(80) NOT NULL,
    sale_price NUMERIC(10,2) NOT NULL,
    is_seasonal BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    source_customer_id INT UNIQUE,
    loyalty_level VARCHAR(30) NOT NULL,
    customer_type VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.fact_sales (
    sales_key BIGSERIAL PRIMARY KEY,
    source_order_item_id BIGINT NOT NULL UNIQUE,
    date_key INT NOT NULL REFERENCES analytics.dim_date(date_key),
    cafe_key INT NOT NULL REFERENCES analytics.dim_cafe(cafe_key),
    product_key INT NOT NULL REFERENCES analytics.dim_product(product_key),
    customer_key INT NOT NULL REFERENCES analytics.dim_customer(customer_key),
    quantity INT NOT NULL,
    revenue NUMERIC(12,2) NOT NULL,
    discount NUMERIC(12,2) NOT NULL,
    order_id BIGINT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_orders_datetime ON operational.orders(order_datetime);
CREATE INDEX IF NOT EXISTS ix_orders_cafe ON operational.orders(cafe_id);
CREATE INDEX IF NOT EXISTS ix_order_items_product ON operational.order_items(product_id);
CREATE INDEX IF NOT EXISTS ix_fact_sales_date ON analytics.fact_sales(date_key);
