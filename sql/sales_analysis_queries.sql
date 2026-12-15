-- ============================================================================
-- sales_analysis_queries.sql  (Oracle Database 12c+)
-- Analytical queries against RETAIL_SALES, DIM_PRODUCT, and DIM_CUSTOMER.
-- ============================================================================

-- Q1. Core Executive KPIs
SELECT COUNT(DISTINCT transaction_id)                               AS total_orders,
       SUM(quantity)                                                AS total_units_sold,
       COUNT(DISTINCT customer_id)                                  AS unique_customers,
       ROUND(SUM(sales_amount), 2)                                  AS net_revenue,
       ROUND(SUM(profit_amount), 2)                                 AS total_profit,
       ROUND(100 * SUM(profit_amount) / SUM(sales_amount), 2)       AS profit_margin_pct,
       ROUND(SUM(sales_amount) / COUNT(DISTINCT transaction_id), 2) AS avg_order_value,
       ROUND(100 * AVG(is_returned), 2)                             AS return_rate_pct
FROM   retail_sales;

-- Q2. Monthly Revenue, Profit, and Order Volume
SELECT TO_CHAR(order_date, 'YYYY-MM') AS year_month,
       COUNT(DISTINCT transaction_id) AS orders,
       SUM(quantity)                  AS units_sold,
       ROUND(SUM(sales_amount), 2)    AS monthly_revenue,
       ROUND(SUM(profit_amount), 2)   AS monthly_profit
FROM   retail_sales
GROUP  BY TO_CHAR(order_date, 'YYYY-MM')
ORDER  BY year_month;

-- Q3. Month-over-Month Growth using LAG()
WITH monthly_totals AS (
    SELECT TO_CHAR(order_date, 'YYYY-MM') AS year_month,
           ROUND(SUM(sales_amount), 2)    AS revenue
    FROM   retail_sales
    GROUP  BY TO_CHAR(order_date, 'YYYY-MM')
)
SELECT year_month,
       revenue,
       LAG(revenue) OVER (ORDER BY year_month) AS prev_month_revenue,
       ROUND(100 * (revenue - LAG(revenue) OVER (ORDER BY year_month))
                 / NULLIF(LAG(revenue) OVER (ORDER BY year_month), 0), 2) AS mom_growth_pct
FROM   monthly_totals
ORDER  BY year_month;

-- Q4. Cumulative (Running) Revenue Over Time
WITH monthly_totals AS (
    SELECT TO_CHAR(order_date, 'YYYY-MM') AS year_month,
           ROUND(SUM(sales_amount), 2)    AS revenue
    FROM   retail_sales
    GROUP  BY TO_CHAR(order_date, 'YYYY-MM')
)
SELECT year_month,
       revenue,
       SUM(revenue) OVER (ORDER BY year_month
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_revenue
FROM   monthly_totals
ORDER  BY year_month;

-- Q5. Regional Revenue, Share, and Profitability
SELECT region,
       COUNT(*)                                              AS orders,
       ROUND(SUM(sales_amount), 2)                           AS revenue,
       ROUND(SUM(profit_amount), 2)                          AS profit,
       ROUND(100 * SUM(sales_amount) / SUM(SUM(sales_amount)) OVER (), 2) AS revenue_share_pct
FROM   retail_sales
GROUP  BY region
ORDER  BY revenue DESC;

-- Q6. Top 10 States by Revenue
SELECT state,
       region,
       COUNT(*)                    AS orders,
       ROUND(SUM(sales_amount), 2) AS revenue
FROM   retail_sales
GROUP  BY state, region
ORDER  BY revenue DESC
FETCH FIRST 10 ROWS ONLY;

-- Q7. Category Performance and Return Rate (JOIN Fact + Product Dimension)
SELECT p.product_category,
       COUNT(*)                                                AS orders,
       SUM(s.quantity)                                         AS units_sold,
       ROUND(SUM(s.sales_amount), 2)                           AS revenue,
       ROUND(SUM(s.profit_amount), 2)                          AS profit,
       ROUND(100 * SUM(s.profit_amount) / SUM(s.sales_amount), 2) AS margin_pct,
       ROUND(100 * AVG(s.is_returned), 2)                      AS return_rate_pct
FROM   retail_sales s
JOIN   dim_product p ON p.product_id = s.product_id
GROUP  BY p.product_category
ORDER  BY revenue DESC;

-- Q8. Top 10 Products by Net Revenue
SELECT p.product_name,
       p.product_category,
       SUM(s.quantity)             AS units_sold,
       ROUND(SUM(s.sales_amount), 2) AS revenue,
       ROUND(SUM(s.profit_amount), 2) AS profit
FROM   retail_sales s
JOIN   dim_product p ON p.product_id = s.product_id
GROUP  BY p.product_name, p.product_category
ORDER  BY revenue DESC
FETCH FIRST 10 ROWS ONLY;

-- Q9. Product Ranking Overall and Within Category (RANK & DENSE_RANK)
WITH product_perf AS (
    SELECT p.product_category,
           p.product_name,
           ROUND(SUM(s.sales_amount), 2) AS revenue
    FROM   retail_sales s
    JOIN   dim_product p ON p.product_id = s.product_id
    GROUP  BY p.product_category, p.product_name
)
SELECT product_category,
       product_name,
       revenue,
       RANK()       OVER (ORDER BY revenue DESC) AS overall_rank,
       DENSE_RANK() OVER (PARTITION BY product_category ORDER BY revenue DESC) AS category_rank
FROM   product_perf
ORDER  BY overall_rank;

-- Q10. Customer Segment Breakdown
SELECT customer_segment,
       COUNT(*)                    AS orders,
       ROUND(SUM(sales_amount), 2) AS revenue,
       ROUND(AVG(sales_amount), 2) AS avg_order_value,
       ROUND(SUM(profit_amount), 2) AS profit
FROM   retail_sales
GROUP  BY customer_segment
ORDER  BY revenue DESC;

-- Q11. Demographic Spend by Age Group and Gender (JOIN Fact + Customer Dimension)
SELECT c.age_group,
       c.gender,
       COUNT(DISTINCT s.customer_id) AS customers,
       COUNT(*)                      AS orders,
       ROUND(SUM(s.sales_amount), 2) AS revenue,
       ROUND(AVG(s.sales_amount), 2) AS avg_order_value
FROM   retail_sales s
JOIN   dim_customer c ON c.customer_id = s.customer_id
GROUP  BY c.age_group, c.gender
ORDER  BY c.age_group, c.gender;

-- Q12. Income Bracket Purchasing Behavior
SELECT c.income_bracket,
       COUNT(DISTINCT s.customer_id) AS customers,
       ROUND(SUM(s.sales_amount), 2) AS revenue,
       ROUND(AVG(s.discount_rate) * 100, 2) AS avg_discount_pct
FROM   retail_sales s
JOIN   dim_customer c ON c.customer_id = s.customer_id
GROUP  BY c.income_bracket
ORDER  BY revenue DESC;

-- Q13. Payment Method Adoption and Average Ticket
SELECT payment_method,
       COUNT(*)                    AS orders,
       ROUND(SUM(sales_amount), 2) AS revenue,
       ROUND(AVG(sales_amount), 2) AS avg_ticket_size
FROM   retail_sales
GROUP  BY payment_method
ORDER  BY revenue DESC;

-- Q14. Delivery Mode SLA and Satisfaction Comparison
SELECT delivery_mode,
       COUNT(*)                             AS orders,
       ROUND(AVG(delivery_days), 2)         AS avg_delivery_days,
       ROUND(AVG(customer_rating), 2)       AS avg_rating,
       ROUND(100 * AVG(is_returned), 2)     AS return_rate_pct
FROM   retail_sales
GROUP  BY delivery_mode
ORDER  BY orders DESC;

-- Q15. High-Value Repeat Customers (HAVING >= 6 Orders)
SELECT c.customer_id,
       c.age_group,
       c.income_bracket,
       COUNT(*)                    AS total_orders,
       ROUND(SUM(s.sales_amount), 2) AS lifetime_revenue,
       ROUND(SUM(s.profit_amount), 2) AS lifetime_profit
FROM   retail_sales s
JOIN   dim_customer c ON c.customer_id = s.customer_id
GROUP  BY c.customer_id, c.age_group, c.income_bracket
HAVING COUNT(*) >= 6
ORDER  BY lifetime_revenue DESC;

-- Q16. Order Value Tier Segmentation (CASE)
SELECT order_tier,
       COUNT(*)                    AS orders,
       ROUND(SUM(sales_amount), 2) AS total_revenue,
       ROUND(100 * AVG(is_returned), 2) AS return_rate_pct
FROM  (SELECT sales_amount,
              is_returned,
              CASE
                  WHEN sales_amount < 2500  THEN 'Low (< 2,500)'
                  WHEN sales_amount < 10000 THEN 'Mid (2,500 - 9,999)'
                  ELSE                           'High (>= 10,000)'
              END AS order_tier
       FROM   retail_sales)
GROUP  BY order_tier
ORDER  BY total_revenue DESC;
