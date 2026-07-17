# Architecture Documentation

**Airline Delay Intelligence Platform v1.0.0**

---

## 1. Architecture Overview

The platform follows a layered architecture with clear separation of concerns across data ingestion, processing, analysis, and presentation layers.

---

## 2. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            EXTERNAL DATA SOURCES                                 │
│                                                                                  │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────────┐  │
│  │  BTS DOT             │  │  OpenWeatherMap      │  │  Airport Codes          │  │
│  │  On-Time Performance │  │  Weather API         │  │  (GitHub/Open Data)     │  │
│  │                      │  │  (Optional)          │  │                         │  │
│  │  transtats.bts.gov   │  │  openweathermap.org  │  │  datasets/airport-codes │  │
│  │  ─────────────────   │  │  ─────────────────   │  │  ────────────────────   │  │
│  │  Monthly ZIP files   │  │  JSON weather data   │  │  CSV airport metadata   │  │
│  │  ~200MB/month        │  │  per airport         │  │  IATA, coords, type     │  │
│  │  34 flight columns   │  │  temperature, wind,  │  │  50K+ airports          │  │
│  │                      │  │  precipitation       │  │  US filtered            │  │
│  └──────────┬──────────┘  └──────────┬──────────┘  └────────────┬──────────────┘  │
│             │                        │                           │                 │
└─────────────┼────────────────────────┼───────────────────────────┼─────────────────┘
              │                        │                           │
              ▼                        ▼                           ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           DATA COLLECTION LAYER                                  │
│                                                                                  │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │                         collector.py                                     │   │
│  │                                                                          │   │
│  │  ┌────────────────┐  ┌──────────────────┐  ┌────────────────────────┐  │   │
│  │  │ Parallel        │  │ ZIP Extraction   │  │ Deduplication          │  │   │
│  │  │ Download        │  │ & CSV Parsing    │  │ & Merge                │  │   │
│  │  │                 │  │                  │  │                        │  │   │
│  │  │ ThreadPool      │  │ zipfile module   │  │ 7-column composite    │  │   │
│  │  │ Executor(4)     │  │ Latin-1 encoding │  │ key dedup              │  │   │
│  │  │ 300s timeout    │  │ Column selection │  │ pd.concat + drop_dup  │  │   │
│  │  └────────┬───────┘  └────────┬─────────┘  └───────────┬────────────┘  │   │
│  │           └───────────────────┼─────────────────────────┘               │   │
│  │                               ▼                                         │   │
│  │                    ┌──────────────────────┐                             │   │
│  │                    │  Parquet Output      │                             │   │
│  │                    │  data/raw/*.parquet  │                             │   │
│  │                    └──────────────────────┘                             │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  ┌───────────────────────┐  ┌────────────────────────────┐                      │
│  │ download_airport_     │  │ download_airline_           │                      │
│  │ lookup()              │  │ lookup()                    │                      │
│  │ GitHub CSV download   │  │ Microsoft samples repo      │                      │
│  └───────────┬───────────┘  └──────────────┬─────────────┘                      │
└──────────────┼──────────────────────────────┼────────────────────────────────────┘
               │                              │
               ▼                              ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          DATA PROCESSING LAYER                                   │
│                                                                                  │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │                         processor.py                                     │   │
│  │                                                                          │   │
│  │  Stage 1: Type Coercion                                                  │   │
│  │  ┌────────────────────────────────────────────────────────────────┐     │   │
│  │  │ FlightDate → datetime  |  Times → HH:MM strings                │     │   │
│  │  │ Delays → float (fillna 0)  |  Ints → Int64  |  bools → 0/1    │     │   │
│  │  └────────────────────────────────────────────────────────────────┘     │   │
│  │                              │                                           │   │
│  │  Stage 2: Semantic Mapping   │                                           │   │
│  │  ┌────────────────────────────────────────────────────────────────┐     │   │
│  │  │ Cancellation codes → reasons  |  Columns → lowercase + rename │     │   │
│  │  └────────────────────────────────────────────────────────────────┘     │   │
│  │                              │                                           │   │
│  │  Stage 3: Feature Engineering│                                           │   │
│  │  ┌────────────────────────────────────────────────────────────────┐     │   │
│  │  │ Delay flags  |  Categories  |  Temporal  |  Distance  |  Cause│     │   │
│  │  │ Airline names│  +30 features                                │     │   │
│  │  └────────────────────────────────────────────────────────────────┘     │   │
│  │                              │                                           │   │
│  │  Stage 4: Cleaning           │                                           │   │
│  │  ┌────────────────────────────────────────────────────────────────┐     │   │
│  │  │ Outlier removal (0.5/99.5%)  |  Missing value handling (>50%) │     │   │
│  │  └────────────────────────────────────────────────────────────────┘     │   │
│  │                              │                                           │   │
│  │                              ▼                                           │   │
│  │                    ┌──────────────────────┐                             │   │
│  │                    │  Parquet Output      │                             │   │
│  │                    │  data/processed/     │                             │   │
│  │                    └──────────────────────┘                             │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────┬───────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           FEATURE STORE                                          │
│                                                                                  │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │                      data/processed/flights.parquet                       │   │
│  │                                                                          │   │
│  │  ~3M rows  |  50+ columns  |  2023-2024  |  14 airlines  |  300+ airports│  │
│  │                                                                          │   │
│  │  Schema:                                                                  │   │
│  │  ├── Temporal: year, month, day, dayofweek, quarter, season, dep_hour   │   │
│  │  ├── Identity: airline, tail_num, flight_num, airline_name              │   │
│  │  ├── Route: origin, dest, origin_city, dest_city, origin_state, dest_state│ │
│  │  ├── Schedule: sched_dep_time, actual_dep_time, sched_arr_time, actual_arr│ │
│  │  ├── Delays: dep_delay, arr_delay, sched_elapsed, actual_elapsed, air_time│ │
│  │  ├── Causes: carrier_delay, weather_delay, nas_delay, security_delay,   │   │
│  │  │          late_aircraft_delay                                         │   │
│  │  ├── Status: cancelled, cancellation_reason, diverted                   │   │
│  │  ├── Distance: distance, distance_km, is_long_haul                     │   │
│  │  └── Engineered: is_delayed, is_severe_delay, delay_category, weekend, │   │
│  │                  time_of_day, primary_delay_cause, elapsed_ratio        │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
└────────────┬──────────────────────┬──────────────────────┬──────────────────────┘
             │                      │                      │
             ▼                      ▼                      ▼
┌────────────────────────┐ ┌────────────────────┐ ┌────────────────────────────┐
│   ANALYSIS ENGINE      │ │   ML PIPELINE      │ │   SQL LAYER                │
│                        │ │                    │ │                            │
│  ┌──────────────────┐  │ │  ┌──────────────┐  │ │  ┌──────────────────────┐  │
│  │  kpis.py          │  │ │  │ prepare_     │  │ │  │ create_schema.sql     │  │
│  │  ──────────────── │  │ │  │ features()   │  │ │  │ ──────────────────── │  │
│  │  8 KPI functions  │  │ │  │              │  │ │  │ PostgreSQL 15+ DDL   │  │
│  │  • Delay rate     │  │ │  │ ColumnTrans- │  │ │  │ flights table        │  │
│  │  • Avg delay      │  │ │  │ former with  │  │ │  │ 8 indexes            │  │
│  │  • OTP            │  │ │  │ Scaler + OHE │  │ │  └──────────────────────┘  │
│  │  • Cancellation   │  │ │  └──────┬───────┘  │ │                            │
│  │  • Passenger hrs  │  │ │         │          │ │  ┌──────────────────────┐  │
│  │  • Revenue loss   │  │ │  ┌──────▼───────┐  │ │  │ analysis.sql          │  │
│  │  • Airline ranks  │  │ │  │ split_data() │  │ │  │ ──────────────────── │  │
│  │  • Airport ranks  │  │ │  │ 80/20 strat. │  │ │  │ 12 analytical queries│  │
│  │  └──────────────────┘  │ │  └──────┬───────┘  │ │  │ • Overall stats      │  │
│  │                        │ │         │          │ │  │ • Airline perf       │  │
│  │  ┌──────────────────┐  │ │  ┌──────▼───────┐  │ │  │ • Airport perf       │  │
│  │  │  eda.py           │  │ │  │ train_models │  │ │  │ • Monthly trends     │  │
│  │  │  ──────────────── │  │ │  │ ()           │  │ │  │ • Day of week        │  │
│  │  │  12 EDA functions │  │ │  │              │  │ │  │ • Time of day        │  │
│  │  │  • Distribution   │  │ │  │ 4 models:    │  │ │  │ • Delay causes       │  │
│  │  │  • Airline comp.  │  │ │  │ LR, RF, GB,  │  │ │  │ • Routes             │  │
│  │  │  • Airport comp.  │  │ │  │ XGBoost      │  │ │  │ • Cancellations      │  │
│  │  │  • Monthly trends │  │ │  └──────┬───────┘  │ │  │ • Hub performance    │  │
│  │  │  • Weekly pattern │  │ │         │          │ │  └──────────────────────┘  │
│  │  │  • Seasonal       │  │ │  ┌──────▼───────┐  │ │                            │
│  │  │  • Time of day    │  │ │  │ evaluate_    │  │ │  ┌──────────────────────┐  │
│  │  │  • Cancellations  │  │ │  │ models()     │  │ │  │ business_kpis.sql     │  │
│  │  │  • Diversions     │  │ │  │              │  │ │  │ ──────────────────── │  │
│  │  │  • Delay causes   │  │ │  │ Accuracy     │  │ │  │ 8 core KPI queries  │  │
│  │  │  • Route analysis │  │ │  │ Precision    │  │ │  │ • Delay rate         │  │
│  │  │  • Summary stats  │  │ │  │ Recall, F1   │  │ │  │ • Avg delay          │  │
│  │  └──────────────────┘  │ │  │ ROC-AUC      │  │ │  │ • OTP, Cancellation  │  │
│  │                        │ │  │ Confusion Mat │  │ │  │ • Peak month         │  │
│  │  ┌──────────────────┐  │ │  └──────┬───────┘  │ │  │ • Best/worst airline │  │
│  │  │  advanced.py      │  │ │         │          │ │  └──────────────────────┘  │
│  │  │  ──────────────── │  │ │  ┌──────▼───────┐  │ │                            │
│  │  │  8 Advanced       │  │ │  │ cross_valid- │  │ │                            │
│  │  │  analytics:       │  │ │  │ ate_model()  │  │ │                            │
│  │  │  • Correlation    │  │ │  │ 5-fold Strat │  │ │                            │
│  │  │  • Pareto         │  │ │  │ K-Fold       │  │ │                            │
│  │  │  • Chi-square     │  │ │  └──────┬───────┘  │ │                            │
│  │  │  • TS decomp.     │  │ │         │          │ │                            │
│  │  │  • Feature imp.   │  │ │  ┌──────▼───────┐  │ │                            │
│  │  │  • Clustering     │  │ │  │ get_feature_ │  │ │                            │
│  │  │  • Hub perform.   │  │ │  │ importance() │  │ │                            │
│  │  └──────────────────┘  │ │  └──────────────┘  │ │                            │
│  └────────────────────────┘ └────────────────────┘ └────────────────────────────┘
             │                          │                          │
             ▼                          ▼                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           OUTPUT / PRESENTATION LAYER                            │
│                                                                                  │
│  ┌─────────────────────────┐  ┌─────────────────────┐  ┌──────────────────────┐ │
│  │ Visualization Engine    │  │ AI Assistant         │  │ Generated Reports    │ │
│  │ charts.py               │  │ assistant.py         │  │                      │ │
│  │ ─────────────────────── │  │ ──────────────────── │  │ ──────────────────── │ │
│  │                         │  │                      │  │                      │ │
│  │ 17 chart functions:     │  │ Provider detection:  │  │ Markdown reports:    │ │
│  │ • Delay distribution    │  │ OpenAI → Gemini →   │  │ • Executive summary  │ │
│  │ • Airline comparison    │  │ Groq → OpenRouter → │  │ • Business report    │ │
│  │ • Airport comparison    │  │ Rule-based fallback │  │ • Technical report   │ │
│  │ • Monthly trends        │  │                      │  │ • Data dictionary    │ │
│  │ • Weekly pattern        │  │ Capabilities:        │  │                      │ │
│  │ • Time of day           │  │ • generate_summary() │  │ SQL exports:         │ │
│  │ • Delay causes          │  │ • answer_question()  │  │ • Schema DDL         │ │
│  │ • Cancellation analysis │  │ • generate_report()  │  │ • Analytical queries │ │
│  │ • Correlation heatmap   │  │                      │  │ • KPI queries        │ │
│  │ • Geographic delay map  │  │ Model: gpt-4o-mini   │  │                      │ │
│  │ • Pareto chart          │  │ Temp: 0.2-0.3        │  │ Serialized models:   │ │
│  │ • Route heatmap         │  │ JSON mode            │  │ *.pkl / *.joblib     │ │
│  │ • ML model comparison   │  │                      │  │                      │ │
│  │ • Confusion matrices    │  │                      │  │                      │ │
│  │ • Feature importance    │  │                      │  │                      │ │
│  │ • Airport clusters      │  │                      │  │                      │ │
│  │ • TS decomposition      │  │                      │  │                      │ │
│  │ • KPI dashboard         │  │                      │  │                      │ │
│  │                         │  │                      │  │                      │ │
│  │ Dual output:            │  │                      │  │                      │ │
│  │ • Interactive HTML      │  │                      │  │                      │ │
│  │ • High-DPI PNG (2x)     │  │                      │  │                      │ │
│  │ Dark theme (#16213e)    │  │                      │  │                      │ │
│  └────────────┬────────────┘  └──────────┬──────────┘  └──────────┬───────────┘ │
│               │                          │                         │             │
│               ▼                          ▼                         ▼             │
│  ┌─────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐    │
│  │ images/              │  │ Console output        │  │ reports/             │    │
│  │ ├── analysis/*.png   │  │ Structured logs       │  │ ├── *.md             │    │
│  │ ├── analysis/*.html  │  │ via structlog         │  │ └── *.html           │    │
│  │ ├── ml/*.png         │  │                      │  │                      │    │
│  │ ├── ml/*.html        │  │                      │  │                      │    │
│  │ └── dashboard/*.png  │  │                      │  │                      │    │
│  └─────────────────────┘  └──────────────────────┘  └──────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Component Descriptions

### 3.1 Data Sources

| Source | Protocol | Frequency | Volume |
|--------|----------|-----------|--------|
| BTS DOT On-Time Performance | HTTPS REST (ZIP download) | Monthly (batch) | ~200MB/month, ~3M rows/year |
| Airport Codes | HTTPS (GitHub raw) | Static reference | ~50K rows (US subset: ~2K) |
| Airline Lookup | HTTPS (GitHub raw) | Static reference | ~30 rows |
| OpenWeatherMap (optional) | HTTPS REST (JSON) | Real-time (future) | Per-airport weather data |

### 3.2 Data Collector (`src/data/collector.py`)

**Responsibilities**:
- Download BTS monthly ZIP files using `requests` with configurable timeout
- Extract CSV from ZIP using `zipfile.ZipFile`
- Select 34 relevant columns via `usecols` predicate
- Parallelise downloads using `concurrent.futures.ThreadPoolExecutor`
- Deduplicate on 7-column composite key
- Download and parse supplementary lookup tables
- Persist results as Parquet files

**Key Design Decisions**:
- Column selection at read time reduces memory usage by ~60%
- Parallel downloads reduce total collection time from ~20 minutes to ~5 minutes
- Parquet format chosen over CSV for 5-10x compression and columnar read efficiency

### 3.3 Data Processor (`src/data/processor.py`)

**Responsibilities**:
- Type coercion (datetime, numeric, boolean, nullable integer)
- Time format conversion (integer HHMM to string HH:MM)
- Column normalization (lowercase, semantic renaming)
- Cancellation code mapping
- Feature engineering (30+ derived features)
- Outlier removal (quantile-based)
- Missing value handling (column-drop threshold)

**Key Design Decisions**:
- Feature engineering is a pure function (input DataFrame -> output DataFrame) for testability
- Outlier thresholds are parameterized for sensitivity analysis
- Missing value threshold (50%) is configurable

### 3.4 Analysis Engine (`src/analysis/`)

Three modules with distinct responsibilities:

| Module | Functions | Primary Use |
|--------|-----------|-------------|
| `kpis.py` | 8 functions | Business stakeholder reporting |
| `eda.py` | 12 functions | Data scientist exploration |
| `advanced.py` | 8 functions | Statistical/ML-adjacent analysis |

All functions accept a DataFrame and return dictionaries (JSON-serializable) for easy integration with dashboards and reports.

### 3.5 ML Pipeline (`src/ml/pipeline.py`)

**Pipeline stages**: prepare_features -> split_data -> train_models -> evaluate_models -> get_feature_importance -> cross_validate_model

**Key Design Decisions**:
- `ColumnTransformer` used for consistent preprocessing of numeric and categorical features
- Top-30 airport limiting prevents one-hot encoding explosion (300+ airports -> 30 + "other")
- Stratified split ensures class balance preservation
- Best model selected by ROC-AUC (most threshold-independent metric)

### 3.6 Visualization Engine (`src/visualization/charts.py`)

**17 chart functions**, each producing both Plotly (interactive) and Matplotlib (static) output where applicable.

**Key Design Decisions**:
- Consistent dark theme applied via `_apply_plotly_theme()` helper
- Dual output ensures compatibility with both web dashboards and print/PDF reports
- Kaleido backend for high-DPI PNG export (2x scale factor)
- Geographic plots use built-in coordinate lookup for major US airports as fallback

### 3.7 AI Assistant (`src/ai/assistant.py`)

**Key Design Decisions**:
- Provider auto-detection via environment variable precedence
- Rule-based fallback ensures the platform works without any API key
- Temperature set to 0.2-0.3 for deterministic, fact-grounded output
- JSON response format enforced for structured downstream processing
- Error handling gracefully degrades to rule-based on any API failure

---

## 4. Data Flow Summary

```
BTS ZIP Files ──→ Download ──→ Extract ──→ Deduplicate ──→ raw/*.parquet
                                                                │
Airport CSV ─────→ Download ────────────────────────────────────┤
                                                                │
Airline CSV ─────→ Download ────────────────────────────────────┤
                                                                │
                                                                ▼
                                                    Clean + Engineer Features
                                                                │
                                                                ▼
                                                    processed/*.parquet
                                                        │       │       │
                                          ┌─────────────┤       │       │
                                          ▼             ▼       │       ▼
                                    KPIs + EDA   ML Pipeline    │   SQL Layer
                                          │             │       │       │
                                          ▼             ▼       │       ▼
                                   Visualizations  Models       │   KPI Queries
                                          │             │       │
                                          ▼             │       │
                                   Dashboard Charts    │       │
                                          │             ▼       │
                                          │       Predictions   │
                                          │             │       │
                                          └──────┬──────┘       │
                                                 ▼              │
                                          AI Assistant ─────────┘
                                                 │
                                                 ▼
                                          Executive Summary
                                          Recommendations
                                          Automated Reports
```

---

## 5. Technology Stack Summary

| Layer | Technologies |
|-------|-------------|
| **Data Ingestion** | Python requests, zipfile, concurrent.futures |
| **Data Processing** | pandas, numpy, scipy |
| **Storage** | Apache Parquet (via pyarrow/fastparquet) |
| **Analysis** | pandas, scipy.stats, scikit-learn (clustering, feature selection) |
| **Machine Learning** | scikit-learn, XGBoost |
| **Visualization** | Plotly, Matplotlib, Seaborn, Kaleido |
| **AI/LLM** | OpenAI Python SDK, structured prompt engineering |
| **SQL** | PostgreSQL 15+, sqlparse |
| **Logging** | structlog |
| **Configuration** | python-dotenv, pyyaml |
| **Notebooks** | Jupyter, ipywidgets, nbformat |
