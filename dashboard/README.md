# Power BI Dashboard — Airline Delay Intelligence Platform

## Overview

The Power BI dashboard provides interactive visualization of airline delay analytics
across five pages with drill-through navigation and dynamic filtering.

## Pages

### 1. Executive Overview
- KPI cards: Total Flights, Delay Rate, Avg Delay, Cancellation Rate, Revenue Loss
- Monthly delay trend line chart
- Airline delay rate bar chart
- Delay cause donut chart
- Geographic delay hotspot map

### 2. Operations Dashboard
- Real-time delay monitoring by hour
- Airport performance heatmap
- Route delay matrix
- Time-of-day delay analysis
- Day-of-week patterns

### 3. Airport Performance
- Airport ranking table with KPIs
- Origin vs destination delay comparison
- Hub performance spider chart
- Airport cluster scatter plot
- Taxi-out / taxi-in analysis

### 4. Airline Ranking
- Airline scorecard (delay rate, on-time %, cancellation %, avg delay)
- Airline trend over time
- Delay cause breakdown by airline
- Fleet utilization analysis

### 5. Delay Prediction
- ML model performance comparison
- Feature importance chart
- Delay probability distribution
- Confusion matrix heatmap
- What-if scenario analyzer

## Data Model

### Tables
- `flights` — Fact table (5M+ rows) with flight-level delay data
- `airlines` — Dimension table (airline code → name mapping)
- `airports` — Dimension table (airport code → name, city, state, lat/lng)
- `calendar` — Date dimension for time intelligence
- `delay_causes` — Dimension table for delay cause categories

### Relationships
- flights.airline → airlines.airline_code (Many-to-One)
- flights.origin → airports.airport_code (Many-to-One)
- flights.dest → airports.airport_code (Many-to-One)
- flights.flight_date → calendar.date (Many-to-One)

### Measures (DAX)
```dax
Total Flights = COUNTROWS(flights)

Delay Rate = DIVIDE(
    COUNTROWS(FILTER(flights, flights[arr_delay] > 15)),
    COUNTROWS(flights)
)

Avg Delay = AVERAGE(flights[arr_delay])

On-Time Performance = DIVIDE(
    COUNTROWS(FILTER(flights, flights[arr_delay] <= 15)),
    COUNTROWS(flights)
)

Cancellation Rate = DIVIDE(
    SUM(flights[cancelled]),
    COUNTROWS(flights)
)

Revenue Loss = [Total Delayed Flights] * 350 * 0.5
```

## Setup Instructions

1. Open Power BI Desktop
2. Get Data → PostgreSQL / CSV / Parquet
3. Load the `flights` table (use the processed parquet file)
4. Load dimension tables from `data/external/`
5. Create relationships as shown above
6. Create DAX measures as defined
7. Build visualizations per page layouts

## Color Theme

Dark professional theme:
- Background: #1a1a2e
- Card Background: #16213e
- Accent 1: #0f3460
- Accent 2: #e94560
- Text: #FFFFFF
- Positive: #00b894
- Negative: #e17055
- Warning: #fdcb6e
