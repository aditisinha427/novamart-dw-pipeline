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

