-- =========================================================
-- BI Queries (PostgreSQL) — Nashville Housing DWH
-- Schema: dwh
-- =========================================================

-- 1) Monthly trend (volume, average, median)
SELECT d.year,
       d.month,
       d.month_name,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.sale_price),2) AS avg_price,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.sale_price))::numeric, 2) AS median_price

FROM dwh.fact_sales f
JOIN dwh.dim_date d ON d.date_key = f.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- 2) Top 10 LandUse by average price (with volume)
SELECT p.land_use,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.sale_price),2) AS avg_price
FROM dwh.fact_sales f
JOIN dwh.dim_property p ON p.property_key = f.property_key
GROUP BY p.land_use
ORDER BY avg_price DESC
LIMIT 10;

-- 3) Top 10 cities by average price (with volume)
SELECT l.property_city,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.sale_price),2) AS avg_price
FROM dwh.fact_sales f
JOIN dwh.dim_location l ON l.location_key = f.location_key
WHERE l.property_city IS NOT NULL AND l.property_city <> ''
GROUP BY l.property_city
ORDER BY avg_price DESC
LIMIT 10;

-- 4) Impact of SoldAsVacant on prices
SELECT v.sold_as_vacant,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.sale_price),2) AS avg_price
FROM dwh.fact_sales f
JOIN dwh.dim_vacant v ON v.vacant_key = f.vacant_key
GROUP BY v.sold_as_vacant
ORDER BY total_sales DESC;

-- 5) Average price per acre by city (filter: >= 30 sales)
SELECT l.property_city,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.price_per_acre),2) AS avg_price_per_acre
FROM dwh.fact_sales f
JOIN dwh.dim_location l ON l.location_key = f.location_key
WHERE f.price_per_acre IS NOT NULL
GROUP BY l.property_city
HAVING COUNT(*) >= 30
ORDER BY avg_price_per_acre DESC
LIMIT 10;

-- 6) Average price by number of bedrooms
SELECT p.bedrooms,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.sale_price),2) AS avg_price
FROM dwh.fact_sales f
JOIN dwh.dim_property p ON p.property_key = f.property_key
WHERE p.bedrooms IS NOT NULL
GROUP BY p.bedrooms
ORDER BY p.bedrooms;

-- 7) Analysis by build decade
SELECT (p.year_built/10)*10 AS decade,
       COUNT(*) AS total_sales,
       ROUND(AVG(f.sale_price),2) AS avg_price
FROM dwh.fact_sales f
JOIN dwh.dim_property p ON p.property_key = f.property_key
WHERE p.year_built IS NOT NULL AND p.year_built >= 1800
GROUP BY decade
ORDER BY decade;

-- 8) Gap between sale price and total assessed value
SELECT d.year,
       ROUND(AVG(f.sale_price - f.total_value),2) AS avg_gap,
       ROUND(AVG(f.sale_price / NULLIF(f.total_value,0)),3) AS avg_ratio
FROM dwh.fact_sales f
JOIN dwh.dim_date d ON d.date_key = f.date_key
WHERE f.total_value IS NOT NULL
GROUP BY d.year
ORDER BY d.year;

-- 9) Price quantiles (robust to outliers)
SELECT
  PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY sale_price) AS q1,
  PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY sale_price) AS median,
  PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY sale_price) AS q3,
  MAX(sale_price) AS max_price
FROM dwh.fact_sales;

-- 10) Top 20 most expensive transactions (with context)
SELECT f.sale_price,
       d.full_date,
       l.property_city,
       p.land_use,
       p.bedrooms,
       p.full_bath,
       f.legal_reference
FROM dwh.fact_sales f
JOIN dwh.dim_date d ON d.date_key = f.date_key
JOIN dwh.dim_location l ON l.location_key = f.location_key
JOIN dwh.dim_property p ON p.property_key = f.property_key
ORDER BY f.sale_price DESC
LIMIT 20;
