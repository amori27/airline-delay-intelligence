-- ============================================================
-- Airline Delay Intelligence Platform — SQL Analysis Queries
-- Compatible with PostgreSQL 15+ / Google BigQuery / SQLite
-- ============================================================

-- 1. Overall Delay Statistics
SELECT
    COUNT(*) AS total_flights,
    ROUND(AVG(arr_delay), 2) AS avg_arrival_delay_min,
    ROUND(MEDIAN(arr_delay), 2) AS median_arrival_delay_min,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS delay_rate_pct,
    ROUND(SUM(CASE WHEN cancelled = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN diverted = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS diversion_rate_pct
FROM flights;

-- 2. On-Time Performance by Airline
SELECT
    airline_name,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay_min,
    ROUND(SUM(CASE WHEN arr_delay <= 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS on_time_pct,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate_pct,
    ROUND(SUM(CASE WHEN arr_delay > 60 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS severe_delay_pct,
    ROUND(SUM(CASE WHEN cancelled = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS cancellation_pct
FROM flights
GROUP BY airline_name
ORDER BY on_time_pct DESC;

-- 3. Airport Performance (Origin)
SELECT
    origin AS airport_code,
    origin_city,
    origin_state,
    COUNT(*) AS departures,
    ROUND(AVG(dep_delay), 1) AS avg_dep_delay_min,
    ROUND(SUM(CASE WHEN dep_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS dep_delay_rate_pct,
    ROUND(AVG(arr_delay), 1) AS avg_arr_delay_min,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS arr_delay_rate_pct
FROM flights
GROUP BY origin, origin_city, origin_state
HAVING COUNT(*) > 1000
ORDER BY arr_delay_rate_pct DESC;

-- 4. Monthly Delay Trends
SELECT
    year,
    month,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate
FROM flights
GROUP BY year, month
ORDER BY year, month;

-- 5. Day of Week Analysis
SELECT
    CASE dayofweek
        WHEN 0 THEN 'Monday'
        WHEN 1 THEN 'Tuesday'
        WHEN 2 THEN 'Wednesday'
        WHEN 3 THEN 'Thursday'
        WHEN 4 THEN 'Friday'
        WHEN 5 THEN 'Saturday'
        WHEN 6 THEN 'Sunday'
    END AS day_name,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate
FROM flights
GROUP BY dayofweek
ORDER BY dayofweek;

-- 6. Time of Day Analysis
SELECT
    CASE
        WHEN dep_hour BETWEEN 0 AND 5 THEN 'RedEye (00-05)'
        WHEN dep_hour BETWEEN 6 AND 11 THEN 'Morning (06-11)'
        WHEN dep_hour BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
        WHEN dep_hour BETWEEN 18 AND 21 THEN 'Evening (18-21)'
        ELSE 'Late Night (22-23)'
    END AS time_period,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate
FROM flights
WHERE dep_hour IS NOT NULL
GROUP BY 1
ORDER BY delay_rate DESC;

-- 7. Delay Cause Breakdown
SELECT
    'Carrier' AS cause,
    ROUND(AVG(carrierdelay), 1) AS avg_delay_min,
    ROUND(SUM(carrierdelay) * 100.0 / NULLIF(SUM(carrierdelay + weatherdelay + nasdelay + securitydelay + lateaircraftdelay), 0), 1) AS pct_of_total
FROM flights WHERE cancelled = 0
UNION ALL
SELECT 'Weather', ROUND(AVG(weatherdelay), 1), ROUND(SUM(weatherdelay) * 100.0 / NULLIF(SUM(carrierdelay + weatherdelay + nasdelay + securitydelay + lateaircraftdelay), 0), 1)
FROM flights WHERE cancelled = 0
UNION ALL
SELECT 'NAS', ROUND(AVG(nasdelay), 1), ROUND(SUM(nasdelay) * 100.0 / NULLIF(SUM(carrierdelay + weatherdelay + nasdelay + securitydelay + lateaircraftdelay), 0), 1)
FROM flights WHERE cancelled = 0
UNION ALL
SELECT 'Security', ROUND(AVG(securitydelay), 1), ROUND(SUM(securitydelay) * 100.0 / NULLIF(SUM(carrierdelay + weatherdelay + nasdelay + securitydelay + lateaircraftdelay), 0), 1)
FROM flights WHERE cancelled = 0
UNION ALL
SELECT 'Late Aircraft', ROUND(AVG(lateaircraftdelay), 1), ROUND(SUM(lateaircraftdelay) * 100.0 / NULLIF(SUM(carrierdelay + weatherdelay + nasdelay + securitydelay + lateaircraftdelay), 0), 1)
FROM flights WHERE cancelled = 0
ORDER BY pct_of_total DESC;

-- 8. Route Analysis (Most Delayed)
SELECT
    origin || ' → ' || dest AS route,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate,
    ROUND(AVG(distance), 0) AS avg_distance_miles
FROM flights
GROUP BY route
HAVING COUNT(*) > 500
ORDER BY avg_delay DESC
LIMIT 20;

-- 9. Cancellation Analysis
SELECT
    cancellationreason,
    COUNT(*) AS cancellations,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct_of_cancellations
FROM flights
WHERE cancelled = 1
GROUP BY cancellationreason
ORDER BY cancellations DESC;

-- 10. Seasonal Analysis
SELECT
    season,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate,
    ROUND(SUM(CASE WHEN cancelled = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS cancellation_rate
FROM flights
GROUP BY season
ORDER BY delay_rate DESC;

-- 11. Hub Performance Comparison
SELECT
    origin AS hub_airport,
    COUNT(*) AS departures,
    ROUND(AVG(dep_delay), 1) AS avg_dep_delay,
    ROUND(SUM(CASE WHEN dep_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS dep_delay_rate,
    ROUND(AVG(arr_delay), 1) AS avg_arr_delay,
    ROUND(AVG(taxi_out), 1) AS avg_taxi_out_min
FROM flights
WHERE origin IN ('ATL','DFW','ORD','DEN','LAX','JFK','SFO','SEA','MIA','IAH','EWR','CLT','PHX','MCO','MSP')
GROUP BY origin
ORDER BY dep_delay_rate DESC;

-- 12. Long-Haul vs Short-Haul Performance
SELECT
    CASE WHEN distance >= 1500 THEN 'Long-Haul (≥1500 mi)'
         WHEN distance >= 500 THEN 'Medium-Haul (500-1499 mi)'
         ELSE 'Short-Haul (<500 mi)'
    END AS haul_type,
    COUNT(*) AS flights,
    ROUND(AVG(arr_delay), 1) AS avg_delay,
    ROUND(SUM(CASE WHEN arr_delay > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS delay_rate
FROM flights
GROUP BY 1
ORDER BY delay_rate DESC;
