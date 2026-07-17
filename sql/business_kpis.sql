-- ============================================================
-- Airline Delay Intelligence — Business KPIs
-- ============================================================

-- KPI 1: Overall Delay Rate
SELECT
    'Delay Rate' AS kpi,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) || '%' AS value
FROM flights;

-- KPI 2: Average Delay (minutes)
SELECT
    'Average Delay (min)' AS kpi,
    ROUND(AVG(arr_delay), 2) AS value
FROM flights;

-- KPI 3: On-Time Performance
SELECT
    'On-Time Performance' AS kpi,
    ROUND(SUM(CASE WHEN arr_delay <= 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) || '%' AS value
FROM flights;

-- KPI 4: Cancellation Rate
SELECT
    'Cancellation Rate' AS kpi,
    ROUND(SUM(cancelled) * 100.0 / COUNT(*), 3) || '%' AS value
FROM flights;

-- KPI 5: Diversion Rate
SELECT
    'Diversion Rate' AS kpi,
    ROUND(SUM(diverted) * 100.0 / COUNT(*), 3) || '%' AS value
FROM flights;

-- KPI 6: Median Delay
SELECT
    'Median Delay (min)' AS kpi,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY arr_delay) AS value
FROM flights;

-- KPI 7: Peak Delay Month
SELECT
    'Peak Delay Month' AS kpi,
    TO_CHAR(flight_date, 'YYYY-MM') AS period,
    ROUND(AVG(arr_delay), 1) AS avg_delay
FROM flights
GROUP BY period
ORDER BY avg_delay DESC
LIMIT 1;

-- KPI 8: Best/Worst Airline
(SELECT 'Best Airline' AS kpi, airline_name AS value, ROUND(AVG(arr_delay), 1) AS metric
 FROM flights GROUP BY airline_name ORDER BY metric LIMIT 1)
UNION ALL
(SELECT 'Worst Airline' AS kpi, airline_name AS value, ROUND(AVG(arr_delay), 1) AS metric
 FROM flights GROUP BY airline_name ORDER BY metric DESC LIMIT 1);
