# Limitations

**Airline Delay Intelligence Platform v1.0.0**

This document describes the current limitations of the platform, their impact on analysis, and planned mitigations.

---

## 1. Data Limitations

### 1.1 Coverage Scope

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| US domestic flights only | International delays, oceanic routes, and non-US carriers are excluded | Add BTS International Airline On-Time Data in v2.0 |
| 14 reporting carriers only | Regional and small carriers not represented | Expand to all BTS-reporting carriers |
| BTS reporting threshold: 1% of domestic scheduled revenue flights | Very small operators excluded | Acceptable; covers >99% of passenger volume |
| No charter or military flights | Non-commercial operations excluded | Scope limitation by design |

### 1.2 Data Granularity

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| Aggregated to flight level | No passenger-level data (booking, connections, baggage) | Integrate Passenger Origin-Destination Survey data |
| No gate-level data | Cannot distinguish gate hold from tarmac delay | Integrate ASPM (Aviation System Performance Metrics) data |
| No weather data | Cannot directly model weather impact | Integrate NOAA weather data in v2.0 |
| No ATC data | Cannot model air traffic control delays | Integrate FAA OPSNET data in v2.0 |
| No crew availability data | Cannot model crew-related delays | Requires proprietary airline data |

### 1.3 Temporal Coverage

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| 24-month window (2023--2024) | Cannot capture long-term trends or cyclical patterns beyond 2 years | Extend to 5-year rolling window in v2.0 |
| Monthly granularity | Intra-month variation and holiday-specific effects smoothed out | Available at daily granularity for analysis functions |
| No real-time data | Cannot provide live delay predictions | Integrate real-time feeds (FlightAware, FlightRadar24) in future versions |

---

## 2. Feature Engineering Limitations

### 2.1 Missing Features

The ML pipeline uses 10 features available at booking time. The following high-predictive-power features are **excluded** for operational reasons:

| Missing Feature | Expected Impact | Reason for Exclusion |
|----------------|----------------|---------------------|
| Weather conditions | +15-20% AUC improvement | Requires external weather API integration |
| Air traffic volume | +5-10% AUC improvement | Requires FAA ASPM data |
| Airport congestion index | +5-8% AUC improvement | Requires real-time arrival/departure queue data |
| Aircraft tail number | +3-5% AUC improvement | Requires schedule mapping and maintenance records |
| Crew assignment | +2-4% AUC improvement | Proprietary airline data |
| Ground handling provider | +1-3% AUC improvement | Proprietary airline data |

### 2.2 Feature Interactions

- **Airline-airport interaction**: Not explicitly modelled (one-hot encoded separately). Interaction terms could improve performance for carrier-specific hub effects
- **Seasonal-hour interaction**: Not modelled (encoded separately). Morning flights in winter vs. summer have different delay profiles
- **Distance-hour interaction**: Long-haul flights departing at different times have distinct patterns

### 2.3 Target Definition

- **Binary threshold**: 15 minutes is standard but somewhat arbitrary. A 10-minute threshold captures more disruptions; a 30-minute threshold focuses on severe delays
- **No differentiation**: A 16-minute delay and a 300-minute delay are treated identically as "delayed". Regression modelling of actual delay minutes is planned for v2.0

---

## 3. Machine Learning Limitations

### 3.1 Model Assumptions

| Model | Assumption | Violation Risk | Mitigation |
|-------|-----------|---------------|-----------|
| Logistic Regression | Linear relationship between log-odds and features | Moderate -- feature interactions and non-linearities exist | Feature engineering captures some non-linearity |
| Random Forest | Stationarity -- training distribution matches test distribution | Low -- temporal split may shift distribution slightly | Use time-based validation in future |
| Gradient Boosting | Same as Random Forest | Same as Random Forest | Same as Random Forest |
| XGBoost | Same as Random Forest | Same as Random Forest | Same as Random Forest |

### 3.2 Temporal Validation

- **Current approach**: Random 80/20 stratified split. This allows future flights to appear in the training set while past flights appear in the test set, creating data leakage
- **Impact**: Cross-validation metrics may be slightly optimistic (1-3% AUC overestimation)
- **Planned fix**: Time-based split (train on months 1-20, test on months 21-24) in v2.0

### 3.3 Class Imbalance

- **Distribution**: Approximately 80% on-time, 20% delayed
- **Impact**: Models may favour the majority class, achieving high accuracy by predicting "on-time" most of the time
- **Current mitigation**: ROC-AUC and F1 score used as primary metrics (not accuracy alone)
- **Planned improvements**: SMOTE oversampling, class-weight adjustment, threshold optimisation in v2.0

### 3.4 Prediction Horizon

- **Current**: Predicts delay status using features available at booking time (no real-time updates)
- **Limitation**: Delay predictions cannot be updated as departure approaches with real-time operational data
- **Planned**: Time-of-day cascading predictions that update 24h, 12h, 6h, and 2h before departure

---

## 4. Visualization Limitations

### 4.1 Interactivity

- **Static charts only**: Generated with Matplotlib/Seaborn, not interactive
- **Impact**: Users cannot zoom, filter, or drill down into specific data points
- **Planned**: Interactive dashboards using Plotly/Dash or Streamlit in v2.0

### 4.2 Geographic Visualisation

- **No map plots**: Flight routes and airport performance are not displayed on geographic maps
- **Planned**: Choropleth maps and flight route visualisation using Folium or Plotly Mapbox

### 4.3 Real-time Updates

- **Static output**: Charts are generated once from the dataset; no live data feed
- **Planned**: Dashboard mode with auto-refresh for ongoing monitoring

---

## 5. AI Integration Limitations

### 5.1 Hallucination Risk

- **Mitigation**: Data is explicitly provided in prompts; "Do not generate generic airline advice" guardrail included
- **Residual risk**: LLM may still infer patterns not present in the data, especially with numerical analysis
- **Recommended**: Always verify AI-generated insights against the statistical analysis

### 5.2 Context Window

- **Limitation**: Large datasets cannot be fully included in the prompt. Only summary statistics and KPIs are provided
- **Impact**: LLM cannot identify individual outlier flights or very granular patterns
- **Mitigated by**: Structured data formatting and focused prompting

### 5.3 Provider Dependency

- **Risk**: External API outages or rate limits can degrade functionality
- **Mitigated by**: Rule-based fallback provides deterministic outputs for all functions
- **Residual risk**: LLM-generated insights are higher quality than rule-based fallback

---

## 6. Infrastructure Limitations

### 6.1 Scalability

| Component | Current Scale | Scalability Limit | Planned Improvement |
|-----------|--------------|-------------------|-------------------|
| Data loading | Single CSV/Parquet file (~500MB) | Memory-bound; ~2GB max on 16GB machine | Chunked loading, Dask integration |
| ML training | Single-machine scikit-learn | Training time scales linearly; >10M rows requires >1hr | Distributed training with Spark MLlib or Dask-ML |
| Visualization | Single-image Matplotlib | Resolution limited; very large datasets may render slowly | Streaming visualisation for large datasets |
| AI assistant | Synchronous API calls | Rate limits vary by provider (100-300 RPM) | Async batching, local model fallback |

### 6.2 Deployment

- **Notebook-oriented**: All functions designed for Python REPL / Jupyter, not production APIs
- **No REST API**: No HTTP interface for programmatic access
- **No authentication**: No user management or API key rotation
- **No monitoring**: No logging, metrics, or alerting infrastructure
- **Planned**: FastAPI wrapper, Docker containerisation, CI/CD pipeline in v2.0

### 6.3 Database

- **PostgreSQL schema defined but not tested at scale**: Queries designed for <5M rows
- **No connection pooling**: Direct psycopg2 connections only
- **No query caching**: Repeated analyses trigger full re-computation
- **Planned**: Connection pooling, materialized views, Redis caching in v2.0

---

## 7. Analysis Limitations

### 7.1 Causal Inference

- **Correlation, not causation**: Statistical analysis identifies associations (e.g., Hub airlines have lower delay rates), but cannot establish causality without controlled experiments or instrumental variable techniques
- **Omitted variable bias**: Without weather, ATC, and operational data, the estimated effects of airline and airport factors may be confounded

### 7.2 Predictive vs. Prescriptive

- **Current**: Descriptive analytics (what happened) and predictive analytics (what might happen)
- **Not yet**: Prescriptive analytics (what should we do about it). The AI assistant provides recommendations, but these are heuristic, not optimised through simulation or counterfactual analysis

### 7.3 Cost Estimation

- **Seat capacity heuristic**: Uses aircraft type average seat counts from a hardcoded dictionary of 31 models. Actual seat capacity varies by configuration and airline
- **Revenue loss estimate**: $50/passenger-hour is a mid-range estimate from industry literature. Actual value varies by airline, route, and passenger segment (business vs. leisure)
- **Passenger count unavailable**: BTS does not report actual passenger counts per flight; estimates are used

---

## 8. Compliance and Privacy

### 8.1 Data Usage

- BTS data is publicly available and may be freely used under US Government Open Data Policy
- No personal passenger data is collected, stored, or processed
- All analysis is aggregate-level; individual flights cannot be linked to specific passengers

### 8.2 AI Data Sending

- Flight-level summary statistics are sent to external AI providers (OpenAI, Google, Groq)
- **No personally identifiable information (PII)** is included in prompts
- Users should review AI provider terms of service regarding data retention
- The rule-based fallback avoids external API calls entirely

---

## 9. Roadmap: Planned Improvements

| Version | Limitation Addressed | Expected Impact |
|---------|---------------------|----------------|
| v1.1 | Time-based train/test split (fixes temporal leakage) | More reliable cross-validation metrics |
| v1.1 | Weather data integration (NOAA) | +15-20% AUC improvement |
| v1.2 | Interactive Plotly/Dash dashboards | Dramatically improved usability |
| v1.2 | Regression model for delay minutes | Enables cost-per-minute estimation |
| v2.0 | Real-time prediction pipeline | Operational delay alerts |
| v2.0 | REST API with FastAPI | Programmatic integration |
| v2.0 | Geographic route visualisation | Spatial delay pattern insights |
| v3.0 | Streaming data architecture | Live delay monitoring |
| v3.0 | Prescriptive analytics engine | Automated operational recommendations |
