-- ============================================================
-- Airline Delay Intelligence — Database Schema
-- Designed for PostgreSQL 15+
-- ============================================================

CREATE TABLE IF NOT EXISTS flights (
    id BIGSERIAL PRIMARY KEY,
    year INTEGER,
    quarter INTEGER,
    month INTEGER,
    dayofmonth INTEGER,
    dayofweek INTEGER,
    flight_date DATE,
    airline VARCHAR(10),
    airline_name VARCHAR(100),
    tail_num VARCHAR(20),
    flight_num VARCHAR(10),
    origin VARCHAR(5),
    origin_city VARCHAR(100),
    origin_state VARCHAR(50),
    dest VARCHAR(5),
    dest_city VARCHAR(100),
    dest_state VARCHAR(50),
    sched_dep_time VARCHAR(5),
    actual_dep_time VARCHAR(5),
    dep_delay FLOAT,
    sched_arr_time VARCHAR(5),
    actual_arr_time VARCHAR(5),
    arr_delay FLOAT,
    cancelled INTEGER DEFAULT 0,
    cancellationcode VARCHAR(1),
    cancellationreason VARCHAR(20),
    diverted INTEGER DEFAULT 0,
    sched_elapsed FLOAT,
    actual_elapsed FLOAT,
    air_time FLOAT,
    distance FLOAT,
    distance_km FLOAT,
    carrierdelay FLOAT DEFAULT 0,
    weatherdelay FLOAT DEFAULT 0,
    nasdelay FLOAT DEFAULT 0,
    securitydelay FLOAT DEFAULT 0,
    lateaircraftdelay FLOAT DEFAULT 0,
    is_delayed INTEGER DEFAULT 0,
    is_severe_delay INTEGER DEFAULT 0,
    delay_category VARCHAR(20),
    dep_hour INTEGER,
    time_of_day VARCHAR(20),
    season VARCHAR(10),
    weekend INTEGER DEFAULT 0,
    is_long_haul INTEGER DEFAULT 0
);

CREATE INDEX idx_flights_date ON flights(flight_date);
CREATE INDEX idx_flights_airline ON flights(airline);
CREATE INDEX idx_flights_origin ON flights(origin);
CREATE INDEX idx_flights_dest ON flights(dest);
CREATE INDEX idx_flights_delayed ON flights(is_delayed);
CREATE INDEX idx_flights_month ON flights(year, month);
CREATE INDEX idx_flights_airline_date ON flights(airline, flight_date);
CREATE INDEX idx_flights_origin_date ON flights(origin, flight_date);
