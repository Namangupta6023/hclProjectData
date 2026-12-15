-- Sample INSERTs (first 10 cleaned rows) for the staging table SALES_STG.
-- Use these only to test the table; use the CSV import wizard for all rows.

INSERT INTO sales_stg VALUES (1, 'ORD-101158', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P014', 'LED Desk Lamp', 'Home & Kitchen', 2, 843.63, 474.2, 1687.26, 738.86, 'Central', 'Chhattisgarh', 'C1182');
INSERT INTO sales_stg VALUES (2, 'ORD-101837', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P028', 'Wireless Earbuds', 'Electronics', 3, 2471.3, 1532.74, 7413.9, 2815.68, 'West', 'Maharashtra', 'C1215');
INSERT INTO sales_stg VALUES (3, 'ORD-102880', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P008', 'Dumbbell Set', 'Sports', 3, 2532.13, 1508.5, 7596.39, 3070.89, 'South', 'Karnataka', 'C1014');
INSERT INTO sales_stg VALUES (4, 'ORD-103151', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P005', 'Cookware Set', 'Home & Kitchen', 1, 2507.42, 1514.94, 2507.42, 992.48, 'North', 'Delhi', 'C1060');
INSERT INTO sales_stg VALUES (5, 'ORD-103453', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P003', 'Bed Sheet Set', 'Home & Kitchen', 3, 1282.43, 656.16, 3847.29, 1878.81, 'South', 'Tamil Nadu', 'C1227');
INSERT INTO sales_stg VALUES (6, 'ORD-103453', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P018', 'Moisturizer', 'Beauty', 1, 554.68, 225.61, 554.68, 329.07, 'South', 'Tamil Nadu', 'C1227');
INSERT INTO sales_stg VALUES (7, 'ORD-103503', '2024-01-01', 2024, 1, 'Jan', '2024-01', 'P014', 'LED Desk Lamp', 'Home & Kitchen', 1, 910.75, 474.5, 910.75, 436.25, 'South', 'Telangana', 'C1006');
INSERT INTO sales_stg VALUES (8, 'ORD-100741', '2024-01-02', 2024, 1, 'Jan', '2024-01', 'P003', 'Bed Sheet Set', 'Home & Kitchen', 2, 1281.33, 663.22, 2562.66, 1236.22, 'North', 'Punjab', 'C1103');
INSERT INTO sales_stg VALUES (9, 'ORD-100744', '2024-01-02', 2024, 1, 'Jan', '2024-01', 'P002', 'Backpack', 'Books & Stationery', 1, 1455.38, 753.61, 1455.38, 701.77, 'North', 'Haryana', 'C1855');
INSERT INTO sales_stg VALUES (10, 'ORD-100744', '2024-01-02', 2024, 1, 'Jan', '2024-01', 'P030', 'Yoga Mat', 'Sports', 5, 917.57, 442.14, 4587.85, 2377.15, 'North', 'Haryana', 'C1855');

COMMIT;
