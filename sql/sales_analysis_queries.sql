-- =====================================================================
-- sales_analysis_queries.sql   (Oracle Database 12c or later)
-- Tables used: SALES (fact) and DIM_PRODUCT (product master)
-- Run each query separately in SQL Developer (select it, press Ctrl+Enter).
-- All results must match reports/test_report.md (Python values).
-- =====================================================================

-- Q1. Total sales (revenue) --------------------------------------------------
SELECT ROUND(SUM(sales_amount), 2) AS total_sales
FROM   sales;

-- Q2. Total orders (an order may have several lines, so count DISTINCT order_id) --
SELECT COUNT(DISTINCT order_id) AS total_orders
FROM   sales;

-- Q3. Monthly revenue (GROUP BY + ORDER BY) ----------------------------------
SELECT TO_CHAR(order_date, 'YYYY-MM') AS year_month,
       ROUND(SUM(sales_amount), 2)    AS monthly_revenue,
       COUNT(DISTINCT order_id)       AS orders
FROM   sales
GROUP  BY TO_CHAR(order_date, 'YYYY-MM')
ORDER  BY year_month;

-- Q4. Region-wise revenue ----------------------------------------------------
SELECT region,
       ROUND(SUM(sales_amount), 2) AS revenue,
       ROUND(100 * SUM(sales_amount) / SUM(SUM(sales_amount)) OVER (), 1) AS pct_of_total
FROM   sales
GROUP  BY region
ORDER  BY revenue DESC;

-- Q5. Category-wise sales (JOIN fact table with product dimension) -----------
SELECT p.category,
       SUM(s.quantity)             AS units_sold,
       ROUND(SUM(s.sales_amount), 2) AS revenue
FROM   sales s
JOIN   dim_product p ON p.product_id = s.product_id
GROUP  BY p.category
ORDER  BY revenue DESC;

-- Q6. Top 10 products by revenue (FETCH FIRST works in Oracle 12c+) ----------
SELECT p.product_name,
       p.category,
       ROUND(SUM(s.sales_amount), 2) AS revenue
FROM   sales s
JOIN   dim_product p ON p.product_id = s.product_id
GROUP  BY p.product_name, p.category
ORDER  BY revenue DESC
FETCH FIRST 10 ROWS ONLY;

-- Q7. Average order value = total revenue / number of distinct orders --------
SELECT ROUND(SUM(sales_amount) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM   sales;

-- Q8. Rank products: RANK() leaves gaps after ties, DENSE_RANK() does not -----
--     Part A: overall ranking.  Part B: ranking inside each category.
SELECT product_name, category, revenue,
       RANK()       OVER (ORDER BY revenue DESC) AS overall_rank,
       DENSE_RANK() OVER (ORDER BY revenue DESC) AS overall_dense_rank
FROM  (SELECT p.product_name, p.category, ROUND(SUM(s.sales_amount), 2) AS revenue
       FROM   sales s JOIN dim_product p ON p.product_id = s.product_id
       GROUP  BY p.product_name, p.category)
ORDER BY overall_rank;

SELECT category, product_name, revenue,
       DENSE_RANK() OVER (PARTITION BY category ORDER BY revenue DESC) AS rank_in_category
FROM  (SELECT p.product_name, p.category, ROUND(SUM(s.sales_amount), 2) AS revenue
       FROM   sales s JOIN dim_product p ON p.product_id = s.product_id
       GROUP  BY p.product_name, p.category)
ORDER BY category, rank_in_category;

-- Q9. Monthly sales with window functions: previous month (LAG) and growth % --
SELECT year_month,
       monthly_revenue,
       LAG(monthly_revenue) OVER (ORDER BY year_month) AS previous_month,
       ROUND(100 * (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year_month))
                 / LAG(monthly_revenue) OVER (ORDER BY year_month), 1) AS mom_growth_pct
FROM  (SELECT TO_CHAR(order_date, 'YYYY-MM') AS year_month,
              ROUND(SUM(sales_amount), 2)    AS monthly_revenue
       FROM   sales
       GROUP  BY TO_CHAR(order_date, 'YYYY-MM'))
ORDER BY year_month;

-- Q10. Running (cumulative) total of revenue ---------------------------------
SELECT year_month,
       monthly_revenue,
       SUM(monthly_revenue) OVER (ORDER BY year_month
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
FROM  (SELECT TO_CHAR(order_date, 'YYYY-MM') AS year_month,
              ROUND(SUM(sales_amount), 2)    AS monthly_revenue
       FROM   sales
       GROUP  BY TO_CHAR(order_date, 'YYYY-MM'))
ORDER BY year_month;

-- ---------------------- Extra queries (WHERE / HAVING / CASE) ---------------

-- Q11. WHERE: revenue by region for the last quarter of 2025 -----------------
SELECT region, ROUND(SUM(sales_amount), 2) AS revenue_q4_2025
FROM   sales
WHERE  order_date >= DATE '2025-10-01' AND order_date < DATE '2026-01-01'
GROUP  BY region
ORDER  BY revenue_q4_2025 DESC;

-- Q12. HAVING: customers who placed 5 or more distinct orders ----------------
SELECT customer_id,
       COUNT(DISTINCT order_id)    AS orders,
       ROUND(SUM(sales_amount), 2) AS total_spent
FROM   sales
GROUP  BY customer_id
HAVING COUNT(DISTINCT order_id) >= 5
ORDER  BY total_spent DESC;

-- Q13. CASE: classify orders by value (Small / Medium / Large) ---------------
SELECT order_size, COUNT(*) AS orders, ROUND(SUM(order_value), 2) AS revenue
FROM  (SELECT order_id,
              SUM(sales_amount) AS order_value,
              CASE WHEN SUM(sales_amount) < 2000  THEN 'Small  (< 2,000)'
                   WHEN SUM(sales_amount) < 6000  THEN 'Medium (2,000 - 5,999)'
                   ELSE                                'Large  (>= 6,000)' END AS order_size
       FROM   sales
       GROUP  BY order_id)
GROUP BY order_size
ORDER BY revenue DESC;

-- Q14. Total customers and total quantity (KPI cards in Power BI) -----------
SELECT COUNT(DISTINCT customer_id) AS total_customers,
       SUM(quantity)               AS total_quantity,
       COUNT(*)                    AS order_lines
FROM   sales;

-- Q15. Profit by category (profit exists because the sample data has a cost column) --
SELECT p.category,
       ROUND(SUM(s.profit), 2) AS profit,
       ROUND(100 * SUM(s.profit) / SUM(s.sales_amount), 1) AS margin_pct
FROM   sales s JOIN dim_product p ON p.product_id = s.product_id
GROUP  BY p.category
ORDER  BY profit DESC;
