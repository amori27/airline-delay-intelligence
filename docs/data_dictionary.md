# Data Dictionary

**Airline Delay Intelligence Platform v1.0.0**

This document provides a complete column-level reference for all data fields in the processing pipeline, from raw BTS input through engineered features.

---

## 1. Raw Data Columns (BTS Source)

These columns are extracted directly from the BTS On-Time Performance monthly ZIP files.

| Column Name | Type | Description | Source | Example Values |
|-------------|------|-------------|--------|---------------|
| `Year` | Integer | Year of flight | BTS DOT | 2023, 2024 |
| `Quarter` | Integer | Calendar quarter (1-4) | BTS DOT | 1, 2, 3, 4 |
| `Month` | Integer | Month of flight (1-12) | BTS DOT | 1, 6, 12 |
| `DayofMonth` | Integer | Day of month (1-31) | BTS DOT | 1, 15, 28 |
| `DayOfWeek` | Integer | Day of week (1=Mon, 7=Sun in BTS) | BTS DOT | 1, 3, 7 |
| `FlightDate` | Date | Flight date (YYYY-MM-DD) | BTS DOT | 2023-06-15 |
| `Reporting_Airline` | String | IATA carrier code | BTS DOT | AA, DL, UA, WN |
| `Tail_Number` | String | Aircraft tail number | BTS DOT | N12345, N98765 |
| `Flight_Number_Reporting_Airline` | String | Carrier flight number | BTS DOT | 1234, 5678 |
| `OriginAirportID` | Integer | Origin airport DOT ID | BTS DOT | 10397, 11292 |
| `Origin` | String | Origin airport IATA code | BTS DOT | ATL, ORD, LAX |
| `OriginCityName` | String | Origin city (City, State) | BTS DOT | Atlanta, GA |
| `OriginStateName` | String | Origin state full name | BTS DOT | Georgia, Illinois |
| `DestAirportID` | Integer | Destination airport DOT ID | BTS DOT | 10397, 11292 |
| `Dest` | String | Destination airport IATA code | BTS DOT | DFW, JFK, SFO |
| `DestCityName` | String | Destination city (City, State) | BTS DOT | Dallas, TX |
| `DestStateName` | String | Destination state full name | BTS DOT | Texas, New York |
| `CRSDepTime` | String | Scheduled departure time (HHMM) | BTS DOT | 0830, 1415, 2359 |
| `DepTime` | String | Actual departure time (HHMM) | BTS DOT | 0845, 1410, NaN |
| `DepDelayMinutes` | Float | Departure delay in minutes (0 = on-time or early) | BTS DOT | 0.0, 15.5, 120.0 |
| `DepDelay` | Float | Departure delay in minutes (negative = early) | BTS DOT | -5.0, 15.5, 120.0 |
| `CRSArrTime` | String | Scheduled arrival time (HHMM) | BTS DOT | 1100, 1645 |
| `ArrTime` | String | Actual arrival time (HHMM) | BTS DOT | 1110, 1730, NaN |
| `ArrDelayMinutes` | Float | Arrival delay in minutes (0 = on-time or early) | BTS DOT | 0.0, 22.0, 180.0 |
| `ArrDelay` | Float | Arrival delay in minutes (negative = early) | BTS DOT | -10.0, 22.0, 180.0 |
| `Cancelled` | Integer | Cancellation flag (1=cancelled, 0=operated) | BTS DOT | 0, 1 |
| `CancellationCode` | String | Cancellation reason code (A-D) | BTS DOT | A, B, C, D, NaN |
| `Diverted` | Integer | Diversion flag (1=diverted, 0=not diverted) | BTS DOT | 0, 1 |
| `CRSElapsedTime` | Float | Scheduled elapsed time in minutes | BTS DOT | 60.0, 330.0 |
| `ActualElapsedTime` | Float | Actual elapsed time in minutes | BTS DOT | 55.0, 360.0 |
| `AirTime` | Float | Actual air time in minutes | BTS DOT | 45.0, 300.0 |
| `Flights` | Float | Number of flights (always 1.0) | BTS DOT | 1.0 |
| `Distance` | Float | Flight distance in miles | BTS DOT | 150.0, 2475.0 |
| `DistanceGroup` | Integer | Distance group (BTS binning) | BTS DOT | 1, 5, 11 |
| `CarrierDelay` | Float | Carrier-attributed delay minutes | BTS DOT | 0.0, 15.0, 90.0 |
| `WeatherDelay` | Float | Weather-attributed delay minutes | BTS DOT | 0.0, 30.0, 120.0 |
| `NASDelay` | Float | NAS (air traffic control) delay minutes | BTS DOT | 0.0, 10.0, 60.0 |
| `SecurityDelay` | Float | Security-related delay minutes | BTS DOT | 0.0, 5.0, 15.0 |
| `LateAircraftDelay` | Float | Late inbound aircraft delay minutes | BTS DOT | 0.0, 20.0, 90.0 |

---

## 2. Cleaned & Renamed Columns

After processing, columns are renamed for consistency and clarity.

| Raw Column | Renamed To | Type | Description | Example Values |
|-----------|-----------|------|-------------|---------------|
| `Reporting_Airline` | `airline` | String | IATA carrier code | AA, DL, UA, WN |
| `Tail_Number` | `tail_num` | String | Aircraft tail number | N12345 |
| `Flight_Number_Reporting_Airline` | `flight_num` | String | Carrier flight number | 1234 |
| `OriginCityName` | `origin_city` | String | Origin city | Atlanta, GA |
| `OriginStateName` | `origin_state` | String | Origin state | Georgia |
| `DestCityName` | `dest_city` | String | Destination city | Dallas, TX |
| `DestStateName` | `dest_state` | String | Destination state | Texas |
| `CRSDepTime` | `sched_dep_time` | String | Scheduled departure (HH:MM) | 08:30, 14:15 |
| `DepTime` | `actual_dep_time` | String | Actual departure (HH:MM) | 08:45, 14:10 |
| `DepDelayMinutes` | `dep_delay` | Float | Departure delay (min, 0=floor) | 0.0, 15.5, 120.0 |
| `CRSArrTime` | `sched_arr_time` | String | Scheduled arrival (HH:MM) | 11:00, 16:45 |
| `ArrTime` | `actual_arr_time` | String | Actual arrival (HH:MM) | 11:10, 17:30 |
| `ArrDelayMinutes` | `arr_delay` | Float | Arrival delay (min, 0=floor) | 0.0, 22.0, 180.0 |
| `CRSElapsedTime` | `sched_elapsed` | Float | Scheduled elapsed time (min) | 60.0, 330.0 |
| `ActualElapsedTime` | `actual_elapsed` | Float | Actual elapsed time (min) | 55.0, 360.0 |
| `AirTime` | `air_time` | Float | Actual air time (min) | 45.0, 300.0 |

---

## 3. Engineered Features

Features created during the feature engineering stage (`processor.py`).

| Column Name | Type | Description | Derivation | Example Values |
|-------------|------|-------------|-----------|---------------|
| `is_delayed` | Integer | Binary delay flag (1 if arrival delay > 15 min) | `(arr_delay > 15).astype(int)` | 0, 1 |
| `is_severe_delay` | Integer | Severe delay flag (1 if arrival delay > 60 min) | `(arr_delay > 60).astype(int)` | 0, 1 |
| `delay_category` | Categorical | Delay severity category | `pd.cut(arr_delay, bins=[...])` | Early, OnTime, Minor, Moderate, Significant, Severe, Critical |
| `year` | Integer | Year from flight_date | `flight_date.dt.year` | 2023, 2024 |
| `month` | Integer | Month from flight_date | `flight_date.dt.month` | 1, 6, 12 |
| `day` | Integer | Day from flight_date | `flight_date.dt.day` | 1, 15, 28 |
| `dayofweek` | Integer | Day of week (0=Mon, 6=Sun) | `flight_date.dt.dayofweek` | 0, 1, 5, 6 |
| `quarter` | Integer | Quarter from flight_date | `flight_date.dt.quarter` | 1, 2, 3, 4 |
| `weekend` | Integer | Weekend flag (1 if Saturday or Sunday) | `dayofweek.isin([5, 6]).astype(int)` | 0, 1 |
| `season` | String | Season derived from month | `month.map({12-2: Winter, 3-5: Spring, 6-8: Summer, 9-11: Fall})` | Winter, Spring, Summer, Fall |
| `dep_hour` | Integer | Scheduled departure hour (0-23) | `sched_dep_time.split(':')[0].astype(int)` | 6, 14, 23 |
| `time_of_day` | Categorical | Time-of-day bucket | `pd.cut(dep_hour, bins=[-1,5,11,17,21,24])` | RedEye, Morning, Afternoon, Evening, LateNight |
| `elapsed_ratio` | Float | Actual/scheduled elapsed time ratio | `actual_elapsed / sched_elapsed` | 0.95, 1.05, 1.30 |
| `distance_km` | Float | Distance in kilometres | `distance * 1.60934` | 241.4, 3984.2 |
| `is_long_haul` | Integer | Long-haul flag (distance >= 1500 mi) | `(distance >= 1500).astype(int)` | 0, 1 |
| `total_delay_breakdown` | Float | Sum of all 5 delay cause columns | `carrier + weather + nas + security + late_aircraft` | 0.0, 45.0, 200.0 |
| `primary_delay_cause` | String | Cause column with highest value per row | `cause_cols.idxmax(axis=1)` | Carrier, Weather, NAS, Security, Late Aircraft |
| `no_delay_breakdown` | Integer | Flag if all cause columns are zero | `(total_breakdown == 0).astype(int)` | 0, 1 |
| `is_cancelled` | Integer | Cancellation flag (integer form) | `cancelled.astype(int)` | 0, 1 |
| `is_diverted` | Integer | Diversion flag (integer form) | `diverted.astype(int)` | 0, 1 |
| `flight_date` | DateTime | Parsed flight date | `pd.to_datetime(flightdate)` | 2023-06-15 |
| `cancellation_reason` | String | Human-readable cancellation reason | `cancellation_code.map({A: Carrier, B: Weather, C: NAS, D: Security})` | Carrier, Weather, NAS, Security, Unknown |
| `airline_name` | String | Full airline name from IATA code | `airline.map(airline_mapping)` | American Airlines, Delta Air Lines |

---

## 4. Lookup Table Columns

### 4.1 Airport Codes (`airport-codes.csv`)

| Column Name | Type | Description | Example Values |
|-------------|------|-------------|---------------|
| `ident` | String | ICAO identifier | KATL, KORD |
| `iata_code` | String | IATA code (may be null for small airports) | ATL, ORD |
| `name` | String | Airport name | Hartsfield-Jackson Atlanta Intl |
| `iso_country` | String | Country code (filtered to "US") | US |
| `latitude_deg` | Float | Latitude in decimal degrees | 33.6407 |
| `longitude_deg` | Float | Longitude in decimal degrees | -84.4277 |
| `elevation_ft` | Float | Elevation in feet | 1026.0 |
| `type` | String | Airport type | airport, heliport |

### 4.2 Airline Lookup (`Airlines.csv`)

| Column Name | Type | Description | Example Values |
|-------------|------|-------------|---------------|
| `Code` | String | IATA carrier code | AA, DL, UA |
| `Description` | String | Full airline name | American Airlines, Delta Air Lines |

---

## 5. ML Feature Columns

Columns used as input to the machine learning pipeline after preprocessing.

| Feature Name | Type | ML Pipeline Processing | Dimension After Encoding |
|-------------|------|----------------------|------------------------|
| `month` | Numeric | StandardScaler | 1 |
| `dayofweek` | Numeric | StandardScaler | 1 |
| `dep_hour` | Numeric | StandardScaler | 1 |
| `distance` | Numeric | StandardScaler | 1 |
| `weekend` | Binary | Passthrough | 1 |
| `airline` | Categorical | OneHotEncoder | ~14-16 |
| `origin` | Categorical | Top 30 + "other", OneHotEncoder | ~31 |
| `dest` | Categorical | Top 30 + "other", OneHotEncoder | ~31 |
| `season` | Categorical | OneHotEncoder | 4 |
| `time_of_day` | Categorical | OneHotEncoder | 5 |
| **Total** | | | **~50-70** |

---

## 6. Cancellation Code Reference

| Code | Reason | Description |
|------|--------|-------------|
| A | Carrier | Cancellation due to carrier operations (maintenance, crew, etc.) |
| B | Weather | Cancellation due to weather conditions |
| C | NAS | Cancellation due to National Airspace System (ATC, runway, etc.) |
| D | Security | Cancellation due to security concerns |
| (empty) | Unknown | Cancellation with no code provided |

---

## 7. Delay Category Boundaries

| Category | ArrDelay Range (minutes) | Description |
|----------|-------------------------|-------------|
| Early | < -1 | Flight arrived more than 1 minute early |
| OnTime | -1 to 0 | Flight arrived within 1 minute of schedule |
| Minor | 1 to 15 | Minor delay, within BTS on-time threshold |
| Moderate | 15 to 30 | Moderate delay (counts as "delayed" by BTS standard) |
| Significant | 30 to 60 | Significant delay affecting connections |
| Severe | 60 to 120 | Severe delay, likely requiring rebooking |
| Critical | > 120 | Critical delay, potential cancellation or next-day rebooking |
