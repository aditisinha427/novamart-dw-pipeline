USE novamart_dw;

-- =====================================================
-- NOVAMART DATA WAREHOUSE
-- BUSINESS ANALYTICAL QUERIES
-- =====================================================


-- =====================================================
-- QUERY 1: MONTH-OVER-MONTH REVENUE GROWTH
-- =====================================================

WITH monthly_revenue AS (

    SELECT
        d.year,
        d.month_number,
        d.month_name,
        COALESCE(SUM(f.revenue), 0) AS total_revenue

    FROM dim_date d

    LEFT JOIN fact_sales f
        ON d.date_key = f.date_key

    GROUP BY
        d.year,
        d.month_number,
        d.month_name

),

revenue_comparison AS (

    SELECT
        year,
        month_number,
        month_name,
        total_revenue,

        LAG(total_revenue) OVER (
            ORDER BY year, month_number
        ) AS previous_month_revenue

    FROM monthly_revenue

)

SELECT
    year,
    month_number,
    month_name,
    total_revenue,
    previous_month_revenue,

    ROUND(
        total_revenue - previous_month_revenue,
        2
    ) AS revenue_change,

    ROUND(
        (
            total_revenue - previous_month_revenue
        ) * 100.0
        / NULLIF(previous_month_revenue, 0),
        2
    ) AS mom_growth_percentage

FROM revenue_comparison

ORDER BY year, month_number;



-- =====================================================
-- QUERY 2: TOP 3 PRODUCTS PER CATEGORY PER REGION
-- =====================================================

WITH product_performance AS (

    SELECT
        s.region,
        p.category_id,
        p.category_name,
        p.product_id,
        p.product_name,

        SUM(f.quantity) AS total_units_sold,
        SUM(f.revenue) AS total_revenue

    FROM fact_sales f

    JOIN dim_product p
        ON f.product_key = p.product_key

    JOIN dim_store s
        ON f.store_key = s.store_key

    GROUP BY
        s.region,
        p.category_id,
        p.category_name,
        p.product_id,
        p.product_name

),

ranked_products AS (

    SELECT
        region,
        category_id,
        category_name,
        product_id,
        product_name,
        total_units_sold,
        total_revenue,

        DENSE_RANK() OVER (
            PARTITION BY region, category_id
            ORDER BY total_revenue DESC
        ) AS product_rank

    FROM product_performance

)

SELECT
    region,
    category_name,
    product_id,
    product_name,
    total_units_sold,
    total_revenue,
    product_rank

FROM ranked_products

WHERE product_rank <= 3

ORDER BY
    region,
    category_name,
    product_rank,
    product_id;



-- =====================================================
-- QUERY 3: CUSTOMER LIFETIME SPEND AND SEGMENTATION
-- =====================================================

WITH customer_spending AS (

    SELECT
        c.customer_id,

        COUNT(DISTINCT f.order_id) AS total_orders,
        SUM(f.quantity) AS total_units_purchased,
        SUM(f.revenue) AS lifetime_spend

    FROM fact_sales f

    JOIN dim_customer c
        ON f.customer_key = c.customer_key

    GROUP BY c.customer_id

)

SELECT
    c.customer_id,
    c.full_name,
    c.email,
    c.loyalty_tier,

    COALESCE(cs.total_orders, 0) AS total_orders,

    COALESCE(
        cs.total_units_purchased, 0
    ) AS total_units_purchased,

    COALESCE(cs.lifetime_spend, 0) AS lifetime_spend,

    CASE

        WHEN COALESCE(cs.lifetime_spend, 0) >= 50000
            THEN 'Platinum'

        WHEN COALESCE(cs.lifetime_spend, 0) >= 25000
            THEN 'Gold'

        WHEN COALESCE(cs.lifetime_spend, 0) >= 10000
            THEN 'Silver'

        ELSE 'Bronze'

    END AS customer_segment

FROM dim_customer c

LEFT JOIN customer_spending cs
    ON c.customer_id = cs.customer_id

WHERE c.is_current = 1

ORDER BY lifetime_spend DESC, c.customer_id;



-- =====================================================
-- QUERY 4: WEEKEND VS WEEKDAY SALES PERFORMANCE
-- =====================================================

SELECT

    CASE
        WHEN d.is_weekend = 1 THEN 'Weekend'
        ELSE 'Weekday'
    END AS day_type,

    COUNT(DISTINCT f.order_id) AS total_orders,

    SUM(f.quantity) AS total_units_sold,

    SUM(f.revenue) AS total_revenue,

    ROUND(
        SUM(f.revenue)
        / NULLIF(COUNT(DISTINCT f.order_id), 0),
        2
    ) AS average_order_value,

    COUNT(DISTINCT d.date_key) AS calendar_days,

    ROUND(
        SUM(f.revenue)
        / NULLIF(COUNT(DISTINCT d.date_key), 0),
        2
    ) AS average_daily_revenue

FROM dim_date d

LEFT JOIN fact_sales f
    ON d.date_key = f.date_key

GROUP BY d.is_weekend

ORDER BY d.is_weekend;