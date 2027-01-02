USE novamart_dw;

SHOW TABLES;

DESCRIBE dim_date;
DESCRIBE dim_customer;
DESCRIBE dim_product;
DESCRIBE dim_store;
DESCRIBE fact_sales;

--b. Verify foregin keys--
SELECT
    CONSTRAINT_NAME,
    TABLE_NAME,
    COLUMN_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'novamart_dw'
AND REFERENCED_TABLE_NAME IS NOT NULL;

--C.Verify referential actions--

SELECT
    CONSTRAINT_NAME,
    UPDATE_RULE,
    DELETE_RULE
FROM information_schema.REFERENTIAL_CONSTRAINTS
WHERE CONSTRAINT_SCHEMA = 'novamart_dw';

--d. Verify indexes
SHOW INDEX FROM dim_date;
SHOW INDEX FROM dim_customer;
SHOW INDEX FROM dim_product;
SHOW INDEX FROM dim_store;
SHOW INDEX FROM fact_sales;

--e.Verify initial record counts
SELECT 'dim_date' AS table_name, COUNT(*) AS row_count
FROM dim_date

UNION ALL

SELECT 'dim_customer', COUNT(*) FROM dim_customer

UNION ALL

SELECT 'dim_product', COUNT(*) FROM dim_product

UNION ALL

SELECT 'dim_store', COUNT(*) FROM dim_store

UNION ALL

SELECT 'fact_sales', COUNT(*) FROM fact_sales;

USE novamart_dw;

-- ============================================
-- POST-ETL DATA VALIDATION
-- ============================================


-- 1. Warehouse table counts

SELECT 'dim_date' AS table_name, COUNT(*) AS total_records
FROM dim_date

UNION ALL

SELECT 'dim_customer', COUNT(*)
FROM dim_customer

UNION ALL

SELECT 'dim_product', COUNT(*)
FROM dim_product

UNION ALL

SELECT 'dim_store', COUNT(*)
FROM dim_store

UNION ALL

SELECT 'fact_sales', COUNT(*)
FROM fact_sales;


-- 2. Source-to-warehouse fact count reconciliation

SELECT
    (SELECT COUNT(*)
     FROM novamart_oltp.order_items) AS source_count,

    (SELECT COUNT(*)
     FROM fact_sales) AS warehouse_count;


-- 3. Source-to-warehouse revenue reconciliation

SELECT
    source_data.expected_revenue,
    warehouse_data.actual_revenue,

    warehouse_data.actual_revenue
        - source_data.expected_revenue AS difference

FROM (
    SELECT SUM(
        quantity * unit_price
        - GREATEST(discount_amount, 0)
    ) AS expected_revenue

    FROM novamart_oltp.order_items
) AS source_data

CROSS JOIN (
    SELECT SUM(revenue) AS actual_revenue
    FROM fact_sales
) AS warehouse_data;


-- 4. Validate fact measures

SELECT
    SUM(quantity <= 0) AS invalid_quantities,
    SUM(unit_price <= 0) AS invalid_prices,
    SUM(discount_amount < 0) AS negative_discounts,
    SUM(revenue < 0) AS negative_revenues,

    SUM(
        revenue <> quantity * unit_price - discount_amount
    ) AS incorrect_revenues

FROM fact_sales;


-- 5. Check duplicate fact records

SELECT
    order_item_id,
    COUNT(*) AS duplicate_count
FROM fact_sales
GROUP BY order_item_id
HAVING COUNT(*) > 1;


-- 6. Check orphaned foreign keys

SELECT COUNT(*) AS orphaned_facts

FROM fact_sales f

LEFT JOIN dim_date d
    ON f.date_key = d.date_key

LEFT JOIN dim_customer c
    ON f.customer_key = c.customer_key

LEFT JOIN dim_product p
    ON f.product_key = p.product_key

LEFT JOIN dim_store s
    ON f.store_key = s.store_key

WHERE d.date_key IS NULL
   OR c.customer_key IS NULL
   OR p.product_key IS NULL
   OR s.store_key IS NULL;


-- 7. Customer SCD Type 2 version counts

SELECT
    COUNT(*) AS total_versions,
    SUM(is_current = 1) AS current_versions,
    SUM(is_current = 0) AS historical_versions
FROM dim_customer;


-- 8. Check exactly one current version per customer

SELECT
    customer_id,
    SUM(is_current = 1) AS current_version_count
FROM dim_customer
GROUP BY customer_id
HAVING SUM(is_current = 1) <> 1;


-- 9. Validate SCD Type 2 date boundaries

SELECT *
FROM dim_customer
WHERE (is_current = 1 AND expiry_date IS NOT NULL)
   OR (is_current = 0 AND expiry_date IS NULL)
   OR (expiry_date <= effective_date);


-- 10. Check overlapping customer versions

SELECT
    a.customer_id,
    a.customer_key AS version_one,
    b.customer_key AS version_two

FROM dim_customer a

JOIN dim_customer b
    ON a.customer_id = b.customer_id
    AND a.customer_key < b.customer_key

WHERE a.effective_date <
      COALESCE(b.expiry_date, '9999-12-31 23:59:59')

  AND b.effective_date <
      COALESCE(a.expiry_date, '9999-12-31 23:59:59');


-- 11. Validate historical customer references

SELECT COUNT(*) AS invalid_customer_versions

FROM fact_sales f

JOIN dim_customer c
    ON f.customer_key = c.customer_key

JOIN novamart_oltp.orders o
    ON f.order_id = o.order_id

WHERE o.order_date < c.effective_date
   OR (
       c.expiry_date IS NOT NULL
       AND o.order_date >= c.expiry_date
   );


-- 12. Check duplicate current customers

SELECT
    full_name,
    email,
    COUNT(*) AS duplicate_count
FROM dim_customer
WHERE is_current = 1
  AND email IS NOT NULL
GROUP BY full_name, email
HAVING COUNT(*) > 1;


-- 13. Validate calendar completeness

SELECT
    MIN(full_date) AS start_date,
    MAX(full_date) AS end_date,
    COUNT(*) AS actual_days,

    DATEDIFF(
        MAX(full_date),
        MIN(full_date)
    ) + 1 AS expected_days

FROM dim_date;


-- 14. Validate total orders and units sold

SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity) AS total_units_sold,
    SUM(revenue) AS total_revenue
FROM fact_sales;

