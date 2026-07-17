# Methodology Documentation

**Airline Delay Intelligence Platform v1.0.0**

This document describes the methodology used for data collection, cleaning, feature engineering, machine learning, and AI integration.

---

## 1. Data Collection Methodology

### 1.1 Primary Data Source: BTS On-Time Performance

The Bureau of Transportation Statistics (BTS) publishes monthly On-Time Performance datasets as ZIP files containing CSV data. These files are the authoritative source for US domestic flight delay data, mandated by 14 CFR Part 234 (Airline Service Quality Performance Reports).

**Collection process**:

1. **URL construction**: Monthly download URLs follow the pattern:
   `https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_{year}_{month}.zip`

2. **Parallel download**: Files are downloaded using `requests` with a 300-second timeout, parallelised across 4 threads via `ThreadPoolExecutor`

3. **Column selection**: Only 34 of the 110+ available BTS columns are loaded, selected for relevance to delay analysis. This reduces memory usage by approximately 60%.

4. **Deduplication**: Records are deduplicated using a 7-column composite key: `(FlightDate, Reporting_Airline, Flight_Number_Reporting_Airline, Origin, Dest, CRSDepTime, CRSArrTime)`. BTS data occasionally contains duplicate rows across monthly file boundaries.

5. **Storage**: Results are serialized to Parquet format for efficient columnar storage and retrieval.

**Coverage**: 24 months (January 2023 -- December 2024) by default, yielding approximately 3 million flight records from 14 reporting carriers across 300+ airports.

### 1.2 Supplementary Data Sources

**Airport Codes**: Downloaded from the `datasets/airport-codes` open-data repository on GitHub. Filtered to US airports (`iso_country == "US"`), providing IATA codes, geographic coordinates, and airport type metadata.

**Airline Lookup**: Carrier code to full airline name mapping sourced from Microsoft PowerBI samples repository.

---

## 2. Data Cleaning Methodology

### 2.1 Type Coercion

All columns undergo type coercion to ensure consistent data types across the dataset:

| Column Group | Method | Rationale |
|-------------|--------|-----------|
| FlightDate | `pd.to_datetime(errors="coerce")` | Ensures consistent date parsing; invalid dates become NaT |
| Time columns (4) | Integer -> string -> HH:MM format | BTS stores times as HHMM integers; converted for readability |
| Delay columns (9) | `pd.to_numeric(errors="coerce").fillna(0)` | Missing delay values assumed to be zero (no delay) |
| Distance columns (5) | `pd.to_numeric(errors="coerce")` | Preserves NaN for statistical calculations |
| Integer columns (5) | `pd.to_numeric(errors="coerce").astype("Int64")` | Nullable integer type preserves missing value information |
| Boolean columns (2) | `pd.to_numeric(errors="coerce").fillna(0).astype(int)` | Binary flags normalized to 0/1 |

### 2.2 Semantic Mapping

- **Cancellation codes**: Mapped from single-letter codes (A/B/C/D) to human-readable reasons (Carrier, Weather, NAS, Security)
- **Column normalization**: All column names converted to lowercase; semantically renamed for clarity (e.g., `Reporting_Airline` -> `airline`, `ArrDelayMinutes` -> `arr_delay`)

### 2.3 Outlier Handling

Arrival delay outliers are removed using quantile-based bounds:

- **Lower bound**: 0.5th percentile of `arr_delay`
- **Upper bound**: 99.5th percentile of `arr_delay`

This removes extreme values (e.g., flights with 500+ minute delays due to data errors or extraordinary events) while preserving legitimate delay data.

### 2.4 Missing Value Handling

- **Column threshold**: Any column with >50% missing values is dropped entirely
- **Remaining values**: Handled per-column in downstream functions (typically `fillna(0)` for delay columns or `fillna("unknown")` for categorical columns)

---

## 3. Feature Engineering Approach

### 3.1 Temporal Features

| Feature | Derivation | Purpose |
|---------|-----------|---------|
| year, month, day | Extracted from flight_date | Temporal granularity for trend analysis |
| dayofweek | flight_date.dt.dayofweek (0=Mon, 6=Sun) | Weekly pattern analysis |
| quarter | flight_date.dt.quarter | Quarterly aggregation |
| weekend | dayofweek.isin([5, 6]).astype(int) | Weekend effect modelling |
| season | Month mapped to Winter/Spring/Summer/Fall | Seasonal pattern analysis |
| dep_hour | Parsed from sched_dep_time string | Time-of-day risk analysis |
| time_of_day | pd.cut(dep_hour, bins=[-1,5,11,17,21,24]) -> 5 buckets | Period-level analysis |

### 3.2 Delay Features

| Feature | Derivation | Purpose |
|---------|-----------|---------|
| is_delayed | (arr_delay > 15).astype(int) | Binary classification target |
| is_severe_delay | (arr_delay > 60).astype(int) | Severe delay identification |
| delay_category | 7-class binning of arr_delay | Multi-class classification target |
| elapsed_ratio | actual_elapsed / sched_elapsed | Schedule adherence metric |
| total_delay_breakdown | Sum of 5 delay cause columns | Total attributed delay |
| primary_delay_cause | Argmax of 5 delay cause columns | Dominant cause identification |
| no_delay_breakdown | Flag if all cause columns are zero | Unattributed delay flag |

### 3.3 Distance Features

| Feature | Derivation | Purpose |
|---------|-----------|---------|
| distance_km | distance * 1.60934 | Metric unit for international readers |
| is_long_haul | (distance >= 1500).astype(int) | Distance-based segmentation |

### 3.4 Airline Names

Full carrier names mapped from IATA codes using a hardcoded dictionary of 16 US carriers, enabling human-readable output in charts and reports.

---

## 4. Machine Learning Methodology

### 4.1 Problem Formulation

**Task**: Binary classification -- predict whether a flight will be delayed (arrival delay > 15 minutes).

**Justification**: The 15-minute threshold aligns with the BTS definition of "delayed" and represents the most operationally relevant binary split (passengers begin to experience meaningful disruption beyond this threshold).

### 4.2 Feature Selection

10 input features are selected based on availability at booking time (no real-time features) and expected predictive power:

- **Numeric** (4): month, dayofweek, dep_hour, distance -- capture temporal and route-level patterns
- **Binary** (1): weekend -- captures demand-driven effects
- **Categorical** (5): airline, origin, dest, season, time_of_day -- capture carrier, airport, and operational context

**Rationale**: Features available at booking time enable pre-flight delay risk scoring. Real-time features (weather, ATC, ground stops) are excluded for this version but planned for future enhancement.

### 4.3 Preprocessing

A `ColumnTransformer` applies:
- `StandardScaler` to numeric features (zero mean, unit variance)
- `OneHotEncoder(handle_unknown="ignore")` to categorical features (binary encoding)
- Binary features passed through unchanged

Airport features (origin, dest) are reduced to the **top 30 most frequent values** before encoding, with all others mapped to "other". This limits the one-hot dimensionality to ~30 features per airport column instead of 300+.

### 4.4 Train/Test Split

```python
train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
```

- **80/20 split**: Standard ratio for datasets of this size (~3M rows provides ~600K test samples)
- **Stratification**: Preserves the class balance (approximately 80% on-time / 20% delayed) in both sets
- **Fixed random state**: Ensures full reproducibility across runs

### 4.5 Model Training

Four models are trained with the following configurations:

| Model | Library | Key Parameters | Training Characteristics |
|-------|---------|---------------|------------------------|
| Logistic Regression | scikit-learn | max_iter=1000, n_jobs=-1 | Fast training (~5-10s); interpretable; linear decision boundary |
| Random Forest | scikit-learn | n_estimators=200, max_depth=15, n_jobs=-1 | Moderate training (~30-60s); robust; feature importance available |
| Gradient Boosting | scikit-learn | max_iter=200 | Moderate training (~60-120s); sequential; strong performance |
| XGBoost | xgboost | eval_metric="logloss", n_jobs=-1 | Fast training (~20-40s); optimised; industry standard |

### 4.6 Evaluation

All models are evaluated on the held-out test set using five metrics:

- **Accuracy**: Overall correct prediction rate
- **Precision**: Of flights predicted delayed, what fraction actually were
- **Recall**: Of actually delayed flights, what fraction were detected
- **F1 Score**: Harmonic mean of precision and recall (balances both)
- **ROC-AUC**: Area under the Receiver Operating Characteristic curve (threshold-independent discrimination ability)

Confusion matrices are computed for all models to analyse error patterns (false positives vs. false negatives).

### 4.7 Cross-Validation

The best model (selected by ROC-AUC) undergoes 5-fold Stratified K-Fold cross-validation:

```python
StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cross_val_score(model, X, y, cv=skf, scoring="roc_auc")
```

This provides a more robust estimate of generalization performance than the single train/test split, reporting mean and standard deviation of ROC-AUC across folds.

### 4.8 Feature Importance

Feature importance is extracted using:
- **Tree-based models**: `feature_importances_` (Gini importance for RF, split-weighted gain for GB/XGB)
- **Logistic Regression**: Mean absolute coefficient values across classes

Results are sorted in descending order and the top 15 features are visualised.

---

## 5. AI Integration Approach

### 5.1 Design Philosophy

The AI assistant is designed as an **augmentation layer**, not a replacement for statistical analysis. All insights are grounded in the actual dataset, with the LLM serving as a narrative generation and pattern interpretation engine.

### 5.2 Provider Strategy

A multi-provider strategy ensures maximum availability:
1. **Primary**: OpenAI GPT-4o-mini (JSON mode, temperature=0.3)
2. **Alternatives**: Google Gemini, Groq, OpenRouter (configurable via environment)
3. **Fallback**: Rule-based engine that generates deterministic outputs using statistical thresholds (no API key required)

### 5.3 Prompt Engineering

**Executive Summary prompt**:

> You are a Senior Airline Operations Analyst at a Fortune 500 consulting firm.
> Analyze the following real flight operations data and provide:
> 1. An executive summary (2-3 paragraphs) identifying the most critical issues
> 2. Three specific, data-driven business recommendations with expected impact
> 3. A severity rating (low/moderate/high/critical)
>
> DATA: [structured KPI context]
>
> IMPORTANT: Base your analysis ONLY on the data provided.
> Do not generate generic airline advice. Be specific and quantitative.
> Return your response as JSON with keys: executive_summary, recommendations, severity.

**Key prompt design principles**:
- Persona specification grounds the response in professional context
- Explicit data provision prevents hallucination
- JSON output format enables structured downstream processing
- Temperature 0.3 ensures deterministic, fact-grounded output
- "Do not generate generic airline advice" guardrail prevents boilerplate responses

### 5.4 Fallback Logic

The rule-based fallback uses statistical thresholds:

| Condition | Severity | Recommendation Triggered |
|-----------|----------|------------------------|
| delay_rate > 30% | Critical | Schedule padding, operational audit |
| delay_rate > 20% | High | Peak-hour buffer, cascade prevention |
| delay_rate > 15% | Moderate | Monitoring, benchmarking |
| delay_rate <= 15% | Low | Maintenance, continuous improvement |
| cancellation_rate > 3% | Any | Fleet reliability investigation |
| best_airline / worst_airline | Any | Best-practice benchmarking |

---

## 6. SQL Methodology

### 6.1 Schema Design

The PostgreSQL schema (`create_schema.sql`) defines a single `flights` table with:
- 52 columns matching the processed data pipeline output
- 8 performance indexes on high-query columns (date, airline, origin, destination, delay status, month, composite airline-date, composite origin-date)

### 6.2 Analytical Queries

12 analytical queries cover:
1. Overall delay statistics
2. On-time performance by airline
3. Airport performance (origin)
4. Monthly delay trends
5. Day-of-week analysis
6. Time-of-day analysis
7. Delay cause breakdown
8. Route analysis (most delayed)
9. Cancellation analysis
10. Seasonal analysis
11. Hub performance comparison
12. Long-haul vs short-haul performance

All queries use standard SQL and are compatible with PostgreSQL 15+, Google BigQuery, and SQLite (with minor syntax adjustments for MEDIAN and PERCENTILE_CONT).
