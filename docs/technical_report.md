# Technical Report: Airline Delay Intelligence Platform

**Version 1.0.0 | July 2026**

---

## Table of Contents

1. [System Architecture](#1-system-architecture)
2. [Data Pipeline](#2-data-pipeline)
3. [Data Dictionary](#3-data-dictionary)
4. [Analysis Methodology](#4-analysis-methodology)
5. [Machine Learning Pipeline](#5-machine-learning-pipeline)
6. [AI Integration](#6-ai-integration)
7. [Limitations and Assumptions](#7-limitations-and-assumptions)
8. [Future Improvements](#8-future-improvements)

---

## 1. System Architecture

The Airline Delay Intelligence Platform follows a modular, layered architecture designed for reproducibility, scalability, and maintainability.

### 1.1 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES LAYER                              │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐                   │
│  │  BTS DOT     │  │ Airport Codes │  │ Airline      │                   │
│  │  On-Time ZIP │  │ (GitHub CSV)  │  │ Lookup CSV   │                   │
│  └──────┬──────┘  └──────┬───────┘  └──────┬───────┘                   │
└─────────┼────────────────┼─────────────────┼────────────────────────────┘
          │                │                 │
          ▼                ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      DATA COLLECTION LAYER                              │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │  collector.py                                            │          │
│  │  - Parallel download (ThreadPoolExecutor, 4 workers)     │          │
│  │  - ZIP extraction and CSV parsing                        │          │
│  │  - Column selection (34 BTS columns)                     │          │
│  │  - Deduplication (7-column composite key)                │          │
│  │  - Parquet serialization                                 │          │
│  └──────────────────────────┬───────────────────────────────┘          │
└─────────────────────────────┼──────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     DATA PROCESSING LAYER                               │
│  ┌───────────────────────────────┐  ┌────────────────────────────────┐ │
│  │  processor.py                  │  │  processor.py                  │ │
│  │  - Type coercion               │  │  - Feature engineering         │ │
│  │  - Time formatting             │  │  - Delay categorisation        │ │
│  │  - Column renaming             │  │  - Temporal features           │ │
│  │  - Missing value handling      │  │  - Distance features           │ │
│  │  - Outlier removal (0.5/99.5%) │  │  - Delay cause attribution     │ │
│  └───────────────────────────────┘  │  - Airline name mapping        │ │
│                                      │  - 30+ engineered features     │ │
│                                      └────────────────────────────────┘ │
└─────────────────────────────┬──────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       FEATURE STORE                                     │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │  data/processed/ (Parquet format)                            │      │
│  │  - Cleaned flight records                                    │      │
│  │  - 50+ columns (raw + engineered)                            │      │
│  │  - Indexed by date, airline, airport                         │      │
│  └──────────────────────────┬───────────────────────────────────┘      │
└─────────────────────────────┼──────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌──────────────────┐ ┌───────────────┐ ┌────────────────┐
│ ANALYSIS ENGINE  │ │  ML PIPELINE  │ │  SQL LAYER     │
│                  │ │               │ │                │
│ kpis.py          │ │ pipeline.py   │ │ create_schema  │
│  - Delay rate    │ │  - LR         │ │ analysis.sql   │
│  - Avg delay     │ │  - RF         │ │ business_kpis  │
│  - OTP           │ │  - GB         │ │                │
│  - Cancellation  │ │  - XGBoost    │ │ PostgreSQL 15+ │
│  - Revenue loss  │ │               │ │                │
│  - Rankings      │ │ 5-fold CV     │ │ 8 indexes      │
│                  │ │               │ │                │
│ eda.py           │ │ Evaluation:   │ │ 12 analysis    │
│  - Distribution  │ │ Accuracy      │ │ queries        │
│  - Comparison    │ │ Precision     │ │                │
│  - Trends        │ │ Recall        │ │ 8 KPI queries  │
│  - Causes        │ │ F1, ROC-AUC   │ │                │
│  - Routes        │ │               │ │                │
│                  │ │               │ │                │
│ advanced.py      │ │               │ │                │
│  - Correlation   │ │               │ │                │
│  - Pareto        │ │               │ │                │
│  - Chi-square    │ │               │ │                │
│  - Decomposition │ │               │ │                │
│  - Clustering    │ │               │ │                │
│  - Feature imp.  │ │               │ │                │
└────────┬─────────┘ └───────┬───────┘ └────────────────┘
         │                   │
         ▼                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      OUTPUT LAYER                                       │
│  ┌────────────────────┐  ┌──────────────────┐  ┌────────────────────┐ │
│  │ Visualization       │  │ AI Assistant      │  │ Reports            │ │
│  │ Engine              │  │                   │  │                    │ │
│  │ charts.py           │  │ assistant.py      │  │ Markdown/HTML      │ │
│  │ - 17 chart functions│  │ - OpenAI/GPT-4o   │  │ - Executive summary│ │
│  │ - Plotly + Matplotlib│ │ - Rule-based      │  │ - Business report  │ │
│  │ - Dark theme        │  │ - Q&A interface   │  │ - Technical report │ │
│  │ - PNG + HTML export │  │ - Report generator │  │                    │ │
│  └────────────────────┘  └──────────────────┘  └────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Component Descriptions

| Component | Module | Description |
|-----------|--------|-------------|
| **Data Collector** | `src/data/collector.py` | Downloads BTS monthly ZIP files in parallel (4 threads), extracts CSV data, selects relevant columns, deduplicates records, and serializes to Parquet format. Also fetches airport codes and airline lookup tables from public GitHub repositories. |
| **Data Processor** | `src/data/processor.py` | Handles type coercion (datetime, numeric, boolean), time formatting (HHMM to HH:MM), column renaming for clarity, missing value handling, outlier removal using quantile bounds (0.5th-99.5th percentile), and feature engineering (30+ derived features). |
| **Feature Store** | `data/processed/` | Parquet files serving as the single source of truth for all downstream analysis. Maintains schema consistency and enables efficient columnar reads. |
| **Analysis Engine** | `src/analysis/` | Three-module analysis suite: `kpis.py` (8 business KPI functions), `eda.py` (12 exploratory analysis functions), `advanced.py` (8 statistical/ML-adjacent analyses). |
| **ML Pipeline** | `src/ml/pipeline.py` | End-to-end machine learning pipeline: feature preparation with ColumnTransformer, 4-model training, evaluation, feature importance extraction, cross-validation, and single-flight prediction. |
| **SQL Layer** | `sql/` | PostgreSQL schema definition, 12 analytical queries, and 8 business KPI queries for production deployment. |
| **Visualization Engine** | `src/visualization/charts.py` | 17 publication-quality chart functions producing both interactive Plotly HTML and static Matplotlib PNG output with consistent dark theme. |
| **AI Assistant** | `src/ai/assistant.py` | LLM-powered analytics assistant supporting OpenAI, Gemini, Groq, and OpenRouter, with automatic fallback to a rule-based engine. Generates executive summaries, answers natural language questions, and produces formatted reports. |

---

## 2. Data Pipeline

### 2.1 Collection

The data collection pipeline (`collector.py`) implements the following stages:

1. **URL Construction**: BTS download URLs follow the pattern `https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_{year}_{month}.zip`
2. **Parallel Download**: `ThreadPoolExecutor` with configurable `max_workers` (default 4) downloads monthly ZIP files concurrently
3. **ZIP Extraction**: Each ZIP contains a single CSV file (Latin-1 encoded, ~200MB per month)
4. **Column Selection**: Only 34 relevant columns are loaded from each CSV to reduce memory usage
5. **Deduplication**: Records are deduplicated on the 7-column composite key: `(FlightDate, Reporting_Airline, Flight_Number_Reporting_Airline, Origin, Dest, CRSDepTime, CRSArrTime)`
6. **Serialization**: Results are saved as Parquet files in `data/raw/` for efficient columnar storage

**Supplementary sources**:
- Airport codes: Fetched from `datasets/airport-codes` GitHub repository, filtered to US airports (`iso_country == "US"`)
- Airline lookup: Fetched from Microsoft PowerBI samples repository

### 2.2 Processing

The processing pipeline (`processor.py`) applies the following transformations:

#### Stage 1: Type Coercion
- `FlightDate`: Converted to datetime via `pd.to_datetime`
- Time columns (`CRSDepTime`, `DepTime`, `CRSArrTime`, `ArrTime`): Converted from integer HHMM to string HH:MM format
- Delay columns: Coerced to numeric with `fillna(0)`
- Integer columns (`Year`, `Quarter`, `Month`, `DayofMonth`, `DayOfWeek`): Converted to nullable Int64
- Boolean columns (`Cancelled`, `Diverted`): Coerced to integer 0/1

#### Stage 2: Semantic Mapping
- Cancellation codes mapped: `A` -> Carrier, `B` -> Weather, `C` -> NAS, `D` -> Security
- Column names normalized to lowercase and renamed for clarity (e.g., `Reporting_Airline` -> `airline`)

#### Stage 3: Feature Engineering
- **Delay flags**: `is_delayed` (arr_delay > 15), `is_severe_delay` (arr_delay > 60)
- **Delay categories**: 7-class categorization (Early, OnTime, Minor, Moderate, Significant, Severe, Critical)
- **Temporal**: Month, day, day-of-week, quarter, weekend flag, season, departure hour, time-of-day bucket
- **Distance**: Distance in km (`distance * 1.60934`), long-haul flag (distance >= 1,500 mi)
- **Delay attribution**: Primary cause (argmax of 5 cause columns), total breakdown, no-breakdown flag
- **Airline names**: Full carrier names mapped from IATA codes (16 carriers)

#### Stage 4: Outlier Handling
- Quantile-based outlier removal on `arr_delay` (0.5th to 99.5th percentile)
- Configurable thresholds for sensitivity analysis

#### Stage 5: Missing Value Handling
- Columns with >50% missing values are dropped entirely
- Remaining missing values handled per-column in downstream functions

### 2.3 Storage Format

All intermediate and final data products use **Apache Parquet** format, chosen for:
- Columnar storage enabling selective column reads
- Built-in compression reducing disk usage by 60-80%
- Schema preservation across pipeline stages
- Cross-language interoperability

---

## 3. Data Dictionary

See the dedicated [Data Dictionary](data_dictionary.md) for the complete column-level reference. Key column groups include:

| Group | Columns | Count |
|-------|---------|-------|
| **Temporal** | year, quarter, month, dayofmonth, dayofweek, flight_date, dep_hour | 7 |
| **Identity** | airline, tail_num, flight_num, airline_name | 4 |
| **Route** | origin, origin_city, origin_state, dest, dest_city, dest_state | 6 |
| **Schedule** | sched_dep_time, actual_dep_time, sched_arr_time, actual_arr_time | 4 |
| **Delay Metrics** | dep_delay, arr_delay, sched_elapsed, actual_elapsed, air_time | 5 |
| **Delay Causes** | carrier_delay, weather_delay, nas_delay, security_delay, late_aircraft_delay | 5 |
| **Status** | cancelled, cancellation_code, cancellation_reason, diverted | 4 |
| **Distance** | distance, distance_km, is_long_haul | 3 |
| **Engineered** | is_delayed, is_severe_delay, delay_category, weekend, season, time_of_day | 6 |

---

## 4. Analysis Methodology

### 4.1 Business KPIs (`kpis.py`)

Eight KPI functions compute core business metrics:

| Function | Metric | Formula |
|----------|--------|---------|
| `calculate_delay_rate` | Delay rate % | (flights with arr_delay > 15) / total_flights * 100 |
| `calculate_avg_delay` | Average delay | Mean/median of arr_delay (all flights and delayed-only) |
| `calculate_on_time_performance` | OTP % | (flights with arr_delay <= 15) / total_flights * 100 |
| `calculate_cancellation_rate` | Cancellation % | cancelled_flights / total_flights * 100 |
| `calculate_passenger_delay_hours` | Passenger delay hours | sum(delay_min * seats * load_factor) / 60 |
| `calculate_revenue_loss` | Revenue loss USD | passenger_delay_hours * $50/hour |
| `rank_airlines` | Airline composite score | Normalised average rank across 4 metrics |
| `rank_airports` | Airport composite score | Normalised average rank across 2 metrics |

**Revenue loss estimation** uses the BTS-standard value-of-time ($50/passenger-hour) with seat estimation via a distance-based heuristic: `seats = distance_miles * 0.012 + 120` (clamped to 60-600).

### 4.2 Exploratory Data Analysis (`eda.py`)

Twelve EDA functions provide comprehensive dataset exploration:

| Function | Description | Statistical Methods |
|----------|-------------|-------------------|
| `delay_distribution` | Distribution statistics with percentiles | Mean, median, std, skew, kurtosis, P10-P99 |
| `airline_comparison` | Per-airline performance metrics | GroupBy aggregations |
| `airport_comparison` | Per-airport performance metrics | GroupBy with std deviation |
| `monthly_trends` | Monthly aggregation | GroupBy month |
| `weekly_trends` | Day-of-week aggregation | GroupBy day_of_week |
| `seasonal_analysis` | Seasonal aggregation | GroupBy season (4 categories) |
| `time_of_day_analysis` | Time bucket aggregation | 5 time-of-day buckets |
| `cancellation_analysis` | Cancellation rates by airline and reason | GroupBy with reason code breakdown |
| `diversion_analysis` | Diversion rates by airline | GroupBy airline |
| `delay_causes` | Delay cause breakdown (total and per-airline) | Sum and percentage calculation |
| `route_analysis` | Top 20 most delayed routes | GroupBy (origin, dest), minimum 10 flights |
| `summary_stats` | Comprehensive overview statistics | All key metrics aggregated |

### 4.3 Advanced Analytics (`advanced.py`)

Eight advanced analytical functions:

| Function | Method | Description |
|----------|--------|-------------|
| `correlation_analysis` | Pearson correlation with p-values | Pairwise correlation matrix for numeric delay columns |
| `pareto_analysis` | Pareto (80/20) principle | Identifies which delay causes account for 80% of total delay minutes |
| `root_cause_analysis` | Chi-square test of independence | Tests whether delay cause distributions differ significantly across airlines |
| `time_series_decomposition` | Moving average decomposition | Decomposes daily delay rate into trend, seasonal, and residual components |
| `feature_importance_analysis` | Mutual information (sklearn) | Ranks features by information-theoretic relevance to delay prediction |
| `airport_clustering` | KMeans clustering | Groups airports into clusters by delay patterns (default k=4) |
| `hub_performance` | Hub benchmarking | Compares top-10 hub airports against non-hub performance |

---

## 5. Machine Learning Pipeline

### 5.1 Overview

The ML pipeline (`pipeline.py`) implements a complete supervised learning workflow for **binary delay prediction** (is_delayed: 0/1, threshold >15 minutes).

### 5.2 Feature Preparation

#### Input Features

| Feature | Type | Processing |
|---------|------|-----------|
| `month` | Numeric | StandardScaler |
| `dayofweek` | Numeric | StandardScaler |
| `dep_hour` | Numeric | StandardScaler |
| `distance` | Numeric | StandardScaler |
| `weekend` | Binary | Passthrough |
| `airline` | Categorical | OneHotEncoder (handle_unknown="ignore") |
| `origin` | Categorical | Top 30 airports + "other", OneHotEncoder |
| `dest` | Categorical | Top 30 airports + "other", OneHotEncoder |
| `season` | Categorical | OneHotEncoder |
| `time_of_day` | Categorical | OneHotEncoder |

#### Preprocessing Pipeline

```python
ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), numeric_features),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical_features),
    ],
    remainder="passthrough"
)
```

The `origin` and `dest` categorical features are reduced to the **top 30 most frequent airports** plus an "other" category to control dimensionality after one-hot encoding. This results in approximately **50-70 output features** depending on the dataset.

### 5.3 Train/Test Split

```python
train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
```

- **80/20 split** with stratification on the target variable
- **random_state=42** for full reproducibility
- Stratification ensures both sets maintain the same delay rate proportion

### 5.4 Models

| Model | Class | Key Parameters | Rationale |
|-------|-------|---------------|-----------|
| **Logistic Regression** | `LogisticRegression` | max_iter=1000, n_jobs=-1 | Linear baseline; interpretable coefficients |
| **Random Forest** | `RandomForestClassifier` | n_estimators=200, max_depth=15, n_jobs=-1 | Ensemble baseline; robust to overfitting |
| **Gradient Boosting** | `GradientBoostingClassifier` | max_iter=200 | Strong sequential learner; sklearn implementation |
| **XGBoost** | `XGBClassifier` | eval_metric="logloss", n_jobs=-1 | Industry-standard gradient boosting; optimized performance |

### 5.5 Evaluation Metrics

| Metric | Definition | Range | Interpretation |
|--------|-----------|-------|---------------|
| **Accuracy** | (TP + TN) / Total | 0-1 | Overall correctness |
| **Precision** | TP / (TP + FP) | 0-1 | When model predicts delay, how often correct |
| **Recall** | TP / (TP + FN) | 0-1 | Of actual delays, how many found |
| **F1 Score** | 2 * (P * R) / (P + R) | 0-1 | Harmonic mean of precision and recall |
| **ROC-AUC** | Area under ROC curve | 0-1 | Discrimination ability across all thresholds |

### 5.6 Cross-Validation

```python
StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cross_val_score(model, X, y, cv=skf, scoring="roc_auc", n_jobs=-1)
```

- **5-fold stratified** cross-validation on the full dataset
- Primary scoring metric: **ROC-AUC** (falls back to accuracy if ROC-AUC fails)
- Results reported as mean +/- standard deviation

### 5.7 Feature Importance

Feature importance is extracted using model-specific mechanisms:
- **Tree-based models** (RF, GB, XGB): `feature_importances_` attribute (Gini importance / gain)
- **Logistic Regression**: Absolute coefficient values (averaged across classes)
- Results sorted in descending order for top-N analysis

### 5.8 Single-Flight Prediction

```python
predict_delay(model, features_dict, preprocessor)
```

Accepts a dictionary of feature values for a single flight, applies the fitted preprocessor, and returns:
- `prediction`: 0 (on-time) or 1 (delayed)
- `probability`: Delay probability (0-1) if model supports `predict_proba`
- `is_delayed`: Boolean convenience flag

---

## 6. AI Integration

### 6.1 Architecture

The `AirlineAnalyticsAssistant` class provides LLM-powered analysis with automatic provider detection and fallback:

```
User Request
    │
    ▼
Provider Detection (env vars)
    │
    ├── OPENAI_API_KEY ──▶ OpenAI GPT-4o-mini
    ├── OPENROUTER_API_KEY ──▶ OpenRouter
    ├── GEMINI_API_KEY ──▶ Google Gemini
    ├── GROQ_API_KEY ──▶ Groq
    └── None ──▶ Rule-based engine (no API required)
```

### 6.2 Capabilities

| Capability | Method | Input | Output |
|-----------|--------|-------|--------|
| **Executive Summary** | `generate_summary(kpis, analysis)` | KPI dict + analysis dict | JSON: summary, severity, recommendations |
| **Q&A** | `answer_question(question, context)` | Natural language question + data context | Text answer |
| **Report Generation** | `generate_report(kpis, analysis, ml_results)` | All results | Formatted Markdown report |

### 6.3 LLM Configuration

- **Model**: gpt-4o-mini (default)
- **Temperature**: 0.3 for summaries (deterministic), 0.2 for Q&A (factual)
- **Response format**: JSON mode for structured output
- **Prompt strategy**: Persona-based ("Senior Airline Operations Analyst at a Fortune 500 consulting firm")
- **Guardrails**: "Base your analysis ONLY on the data provided. Do not generate generic airline advice."

### 6.4 Fallback Engine

The rule-based fallback generates:
- **Severity rating**: Based on delay rate thresholds (low <15%, moderate 15-20%, high 20-30%, critical >30%)
- **Recommendations**: Contextual suggestions based on KPI values (e.g., high cancellation rate triggers fleet reliability recommendation)
- **Executive summary**: Narrative combining key metrics with comparative context

---

## 7. Limitations and Assumptions

### 7.1 Data Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| BTS data only covers US domestic flights | Cannot generalise to international operations | Platform is extensible to international datasets |
| Data is 2023-2024 only | May not capture longer-term trends or anomalies | Configurable year range; easy to extend |
| Delay cause attribution is BTS-reported | Some causes may be misclassified by carriers | Cross-validate with weather data when available |
| No real-time data | Analysis is retrospective | Designed as batch analytics; real-time extension planned |
| Missing seat count data | Passenger estimates rely on heuristic | Distance-based heuristic validated against BTS averages |

### 7.2 Methodology Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| Delay threshold fixed at 15 minutes | Industry standard but arbitrary | Configurable threshold parameter |
| Revenue loss uses $50/hr value of time | BTS standard but may not reflect actual costs | Parameterizable; alternative rates can be specified |
| Outlier removal at 0.5/99.5 percentiles | May exclude valid extreme events | Quantile thresholds are configurable |
| Categorical encoding limited to top 30 airports | Rare airports grouped as "other" | Top-N is configurable; sufficient for major carrier analysis |

### 7.3 ML Model Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| ROC-AUC of 0.68-0.72 is moderate | Model cannot serve as standalone decision tool | Best used as one input among many |
| No weather features in current model | Weather is a major delay cause | Weather API integration planned |
| No real-time features (ATC, ground stops) | Cannot predict突发 events | Feature store designed for real-time extension |
| Training on 24 months may not generalise | Patterns may shift seasonally or structurally | Retraining pipeline can be scheduled |
| Single-flight prediction lacks confidence intervals | Point estimates only | Bootstrap or conformal prediction planned |

### 7.4 Scope Limitations

- Analysis focuses on **arrival delay** as the primary metric; departure delay analysis is secondary
- **Cancellation and diversion** analysis is descriptive only; no predictive modelling for these outcomes
- **Passenger-level impact** is estimated, not measured (no actual passenger data)
- **Geographic analysis** limited to US domestic airports; no international coverage

---

## 8. Future Improvements

### 8.1 Data Pipeline Enhancements

| Enhancement | Priority | Effort | Description |
|------------|----------|--------|-------------|
| Weather API integration | High | Medium | Incorporate OpenWeatherMap data for weather-specific delay modelling |
| Real-time data streaming | Medium | High | Apache Kafka pipeline for live flight tracking |
| Historical data extension | Low | Low | Extend to 10+ years for long-term trend analysis |
| International flight data | Medium | High | Incorporate IATA international on-time data |

### 8.2 ML Pipeline Enhancements

| Enhancement | Priority | Effort | Description |
|------------|----------|--------|-------------|
| Deep learning models | Medium | High | LSTM/Transformer for time-series delay prediction |
| Graph neural networks | Low | High | Model airport network for cascading delay prediction |
| Hyperparameter tuning | High | Medium | Optuna/GridSearch for automated hyperparameter optimisation |
| Multi-class classification | Medium | Medium | Predict delay severity category (Minor/Moderate/Severe) |
| Conformal prediction | Medium | Medium | Prediction intervals with guaranteed coverage |
| Feature store with real-time features | High | High | Live ATC, weather, and ground stop data integration |

### 8.3 Platform Enhancements

| Enhancement | Priority | Effort | Description |
|------------|----------|--------|-------------|
| REST API deployment | High | Medium | FastAPI service for real-time delay prediction |
| Airflow DAG orchestration | Medium | Medium | Automated daily/weekly pipeline execution |
| Streamlit dashboard | Medium | Low | Interactive web dashboard for non-technical users |
| Automated report scheduling | Medium | Low | Weekly email reports via cron/Airflow |
| PostgreSQL deployment | Medium | Medium | Production SQL schema with data refresh pipeline |
| A/B testing framework | Low | High | Measure impact of operational changes |

---

*This technical report was generated by the Airline Delay Intelligence Platform v1.0.0. For business findings, see the [Business Report](business_report.md). For data definitions, see the [Data Dictionary](data_dictionary.md).*
