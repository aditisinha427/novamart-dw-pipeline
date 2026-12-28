
USE novamart_oltp;

-- Verify record counts--

SELECT 'Categories' AS table_name, COUNT(*) AS total_records
FROM categories

UNION ALL

SELECT 'Stores', COUNT(*) FROM stores

UNION ALL

SELECT 'Products', COUNT(*) FROM products

UNION ALL

SELECT 'Customers', COUNT(*) FROM customers

UNION ALL

SELECT 'Orders', COUNT(*) FROM orders

UNION ALL

SELECT 'Order_Items', COUNT(*) FROM order_items;

--Verify missing customer emails--

SELECT
    COUNT(*) AS total_customers,
    SUM(email IS NULL) AS missing_emails,
    ROUND(
        SUM(email IS NULL) * 100.0 / COUNT(*), 2
    ) AS missing_percentage
FROM customers;

--Verify inconsistent customer names--

SELECT
    customer_id,
    full_name
FROM customers
WHERE
    BINARY full_name <> BINARY TRIM(full_name)
    OR BINARY full_name = BINARY UPPER(full_name);

--Verify inconsistent product names--

SELECT
    product_id,
    product_name
FROM products
WHERE
    BINARY product_name <> BINARY TRIM(product_name)
    OR BINARY product_name = BINARY UPPER(product_name);

--Verify duplicate customers--

SELECT
    LOWER(TRIM(full_name)) AS normalized_name,
    LOWER(TRIM(email)) AS normalized_email,
    COUNT(*) AS occurrences,
    GROUP_CONCAT(customer_id) AS customer_ids
FROM customers
WHERE email IS NOT NULL
GROUP BY
    LOWER(TRIM(full_name)),
    LOWER(TRIM(email))
HAVING COUNT(*) > 1;

--Verify negative discounts--

SELECT
    COUNT(*) AS total_order_items,
    SUM(discount_amount < 0) AS negative_discounts,
    ROUND(
        SUM(discount_amount < 0) * 100.0 / COUNT(*), 2
    ) AS anomaly_percentage
FROM order_items;

--Verify historical date range--

SELECT
    MIN(order_date) AS earliest_order,
    MAX(order_date) AS latest_order,
    COUNT(
        DISTINCT DATE_FORMAT(order_date, '%Y-%m')
    ) AS months_covered
FROM orders;

--Verify items per order--

SELECT
    MIN(item_count) AS minimum_items,
    MAX(item_count) AS maximum_items,
    ROUND(AVG(item_count), 2) AS average_items
FROM (
    SELECT
        o.order_id,
        COUNT(oi.order_item_id) AS item_count
    FROM orders o
    LEFT JOIN order_items oi
        ON o.order_id = oi.order_id
    GROUP BY o.order_id
) AS order_summary;

--Verify quantity and price ranges--

SELECT
    MIN(quantity) AS min_quantity,
    MAX(quantity) AS max_quantity
FROM order_items;

SELECT
    MIN(unit_price) AS min_price,
    MAX(unit_price) AS max_price
FROM products;


