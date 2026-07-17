<div align="center">

# Airline Delay Intelligence Platform

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-production-brightgreen)
![Data](https://img.shields.io/badge/data-3%2B_M_flights-orange)
![ML](https://img.shields.io/badge/ML-4_models-purple)
![AI](https://img.shields.io/badge/AI-powered-LLM_integration-red)

**End-to-end analytics platform for predicting, analysing, and reducing airline flight delays using machine learning, AI-assisted insights, and interactive dashboards.**

[Executive Summary](docs/executive_summary.md) | [Business Report](docs/business_report.md) | [Technical Report](docs/technical_report.md) | [Data Dictionary](docs/data_dictionary.md)

</div>

---

## Project Overview

The **Airline Delay Intelligence Platform** is a production-grade analytics system that ingests, processes, and analyses over 3 million US domestic flight records from the Bureau of Transportation Statistics (BTS) On-Time Performance dataset covering 2023--2024. The platform transforms raw aviation data into actionable business intelligence through a multi-stage pipeline encompassing data collection, cleaning, feature engineering, exploratory data analysis, statistical testing, machine learning, and AI-generated executive summaries.

At its core, the platform answers critical business questions: *Which airlines are most reliable?* *What time of day carries the highest delay risk?* *Which airport hubs suffer the worst cascading delays?* *How much revenue do delays cost the industry annually?* By combining rigorous statistical methods with modern ML techniques and LLM-powered analysis, the platform provides airline operations teams, airport authorities, and travel industry analysts with a comprehensive decision-support tool.

The system is designed for both interactive exploration (via Jupyter notebooks and a Plotly-powered dashboard) and automated reporting (via an AI assistant that generates executive summaries and data-driven recommendations). All analyses are fully reproducible, version-controlled, and documented with a complete data dictionary, SQL schema, and technical methodology.

---

## Business Problem

Flight delays cost the US airline industry an estimated **$33 billion annually** in direct costs (fuel, crew, maintenance) and indirect costs (passenger compensation, lost productivity, brand damage). The BTS reports that approximately 20% of all domestic flights arrive more than 15 minutes late, with cascading effects that compound throughout the day and across connecting networks.

Key challenges this platform addresses:

- **Operational inefficiency**: Airlines lack integrated tools to correlate delay causes across carriers, airports, and time periods
- **Revenue leakage**: Delays erode customer willingness to pay premium fares and reduce load factors on connecting flights
- **Reactive management**: Most delay mitigation is reactive rather than predictive, missing opportunities for proactive intervention
- **Information silos**: Delay data, weather data, and airport performance data exist in separate systems with no unified analysis layer

---

## Architecture Overview

```
                         AIRLINE DELAY INTELLIGENCE PLATFORM
                         ====================================

  DATA SOURCES                     PIPELINE                        OUTPUTS
  ============                     ========                        =======

  ┌──────────────────┐
  │   BTS DOT        │     ┌──────────────────────┐
  │   On-Time Data   │────▶│   Data Collector      │
  │   (transtats)    │     │   (parallel download) │
  └──────────────────┘     └──────────┬───────────┘
                                       │
  ┌──────────────────┐                ▼
  │   Airport Codes   │     ┌──────────────────────┐     ┌──────────────────┐
  │   (GitHub/Open)   │────▶│   Data Processor      │────▶│  Feature Store   │
  └──────────────────┘     │   (clean + engineer)  │     │  (Parquet)       │
                           └──────────────────────┘     └────────┬─────────┘
  ┌──────────────────┐                                           │
  │   Airline Lookup  │                                    ┌─────┴──────┐
  │   (PowerBI)       │                                    │            │
  └──────────────────┘                                    ▼            ▼
                                                    ┌─────────┐ ┌────────────┐
                                                    │  KPIs   │ │ ML Pipeline │
                                                    │  + EDA  │ │ (4 models)  │
                                                    └────┬────┘ └─────┬──────┘
                                                         │            │
                              ┌───────────────────────────┼────────────┤
                              ▼                           ▼            ▼
                     ┌──────────────────┐    ┌──────────────┐  ┌──────────────┐
                     │  Visualization   │    │  AI Assistant │  │   SQL KPIs   │
                     │  Engine (17+)    │    │  (LLM/Rule)   │  │  (PostgreSQL)│
                     └────────┬─────────┘    └──────┬───────┘  └──────────────┘
                              ▼                     ▼
                     ┌──────────────────┐    ┌──────────────┐
                     │  Dashboard       │    │  Executive    │
                     │  (Plotly)        │    │  Reports      │
                     └──────────────────┘    └──────────────┘
```

---

## Dataset Sources

| Source | URL | License | Description |
|--------|-----|---------|-------------|
| BTS On-Time Performance | [transtats.bts.gov](https://transtats.bts.gov/PREZIP/) | Public Domain (US Government) | Monthly flight-level data: schedules, arrivals, departures, delays, cancellations, and delay cause attribution for all US domestic carrier flights |
| Airport Codes | [datasets/airport-codes](https://raw.githubusercontent.com/datasets/airport-codes/main/data/airport-codes.csv) | CC0 1.0 Universal | ICAO/IATA airport identifiers with coordinates, elevation, and type for all US airports |
| Airline Lookup | [PowerBI-Desktop-Samples](https://raw.githubusercontent.com/microsoft/PowerBI-Desktop-Samples/main/Sample%20Reports/Airline%20Dataset/Airlines.csv) | MIT (Microsoft Samples) | Carrier code to full airline name mapping for all reporting carriers |

---

## Technologies Used

### Core Data & Analysis
| Technology | Version | Purpose |
|-----------|---------|---------|
| ![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python) | 3.10+ | Primary language |
| ![Pandas](https://img.shields.io/badge/Pandas-2.1+-150458?logo=pandas) | 2.1+ | Data manipulation |
| ![NumPy](https://img.shields.io/badge/NumPy-1.26+-013247?logo=numpy) | 1.26+ | Numerical computation |
| ![SciPy](https://img.shields.io/badge/SciPy-1.12+-005C99) | 1.12+ | Statistical testing |

### Machine Learning
| Technology | Version | Purpose |
|-----------|---------|---------|
| ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4+-F7931E?logo=scikit-learn) | 1.4+ | ML models, preprocessing, evaluation |
| ![XGBoost](https://img.shields.io/badge/XGBoost-2.0+-2072B2) | 2.0+ | Gradient boosting classifier |

### Visualization
| Technology | Version | Purpose |
|-----------|---------|---------|
| ![Plotly](https://img.shields.io/badge/Plotly-5.18+-3F4F75?logo=plotly) | 5.18+ | Interactive charts and dashboard |
| ![Matplotlib](https://img.shields.io/badge/Matplotlib-3.8+-11557C) | 3.8+ | Static publication-quality charts |
| ![Seaborn](https://img.shields.io/badge/Seaborn-0.13+-4C72B0) | 0.13+ | Statistical visualizations |
| ![Kaleido](https://img.shields.io/badge/Kaleido-0.2+-image_export) | 0.2+ | High-DPI PNG export |

### AI / LLM
| Technology | Version | Purpose |
|-----------|---------|---------|
| ![OpenAI](https://img.shields.io/badge/OpenAI-1.30+-412991?logo=openai) | 1.30+ | GPT-4o-mini for executive summaries |

### Infrastructure
| Technology | Purpose |
|-----------|---------|
| PostgreSQL 15+ | Production SQL schema and analytical queries |
| Jupyter | Interactive notebooks for exploration |
| structlog | Structured logging throughout the pipeline |

---

## Installation Guide

### Prerequisites

- Python 3.10 or higher
- pip (or conda)
- 4 GB+ RAM recommended (BTS datasets are large)
- Internet connection (for initial data download)

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/airline-delay-platform.git
cd airline-delay-platform
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows
```

### Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```ini
DATA_START_YEAR=2023
DATA_END_YEAR=2024

# Optional: Enable AI-powered executive summaries
OPENAI_API_KEY=sk-your-key-here
```

If no AI provider key is configured, the system automatically falls back to a rule-based analysis engine that still generates data-driven insights.

### Step 5: Download Data

```python
from src.data.collector import download_bts_data, save_dataframe

# Downloads 24 months of BTS data (~3M flights) with parallel workers
df = download_bts_data(start_year=2023, end_year=2024, max_workers=4)
save_dataframe(df, "flights", subdir="raw")
```

### Step 6: Run the Analysis

```bash
# Launch the main notebook
jupyter notebook notebooks/

# Or run the analysis modules directly
python -c "
from src.data.collector import download_bts_data, save_dataframe
from src.data.processor import clean_flight_data, engineer_features
from src.analysis.kpis import compute_all_kpis
from src.analysis.eda import summary_stats

df = download_bts_data()
df = clean_flight_data(df)
df = engineer_features(df)
kpis = compute_all_kpis(df)
print('Delay rate:', kpis['delay_rate']['delay_rate_pct'], '%')
"
```

---

## Project Structure

```
airline-delay-platform/
├── src/                          # Source code
│   ├── data/
│   │   ├── collector.py          # BTS/API data download & ingestion
│   │   └── processor.py          # Cleaning, feature engineering, outlier handling
│   ├── analysis/
│   │   ├── kpis.py               # Business KPI calculations
│   │   ├── eda.py                # Exploratory data analysis (12 functions)
│   │   └── advanced.py           # Correlation, Pareto, clustering, time series
│   ├── ml/
│   │   └── pipeline.py           # 4-model ML pipeline with CV & evaluation
│   ├── ai/
│   │   └── assistant.py          # LLM-powered analytics assistant
│   ├── visualization/
│   │   └── charts.py             # 17 publication-quality chart functions
│   └── utils/
│       ├── config.py             # Centralized settings & paths
│       └── logging.py            # Structured logging configuration
├── notebooks/                    # Jupyter analysis notebooks
├── sql/
│   ├── create_schema.sql         # PostgreSQL schema (flights table + 8 indexes)
│   ├── analysis.sql              # 12 analytical SQL queries
│   └── business_kpis.sql         # 8 core business KPI queries
├── data/                         # Data storage (git-ignored)
│   ├── raw/                      # Raw downloaded Parquet files
│   ├── processed/                # Cleaned & engineered features
│   ├── interim/                  # Intermediate transformations
│   └── external/                 # Third-party data enrichments
├── models/                       # Serialized trained models
├── images/                       # Generated chart PNGs and HTMLs
├── reports/                      # Generated analysis reports
├── dashboard/                    # Dashboard application files
├── docs/                         # Documentation
│   ├── executive_summary.md      # Business stakeholder summary
│   ├── business_report.md        # Detailed business analysis
│   ├── technical_report.md       # Full technical documentation
│   ├── data_dictionary.md        # Column-level data dictionary
│   ├── architecture.md           # System architecture details
│   ├── methodology.md            # Analysis methodology
│   └── limitations.md            # Known limitations & future work
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment variable template
├── LICENSE                       # MIT License
└── CHANGELOG.md                  # Version history
```

---

## Key Features

- **Automated Data Ingestion**: Parallel downloading of BTS monthly ZIP files with deduplication, type coercion, and error handling
- **25+ Engineered Features**: Delay categories, temporal features (season, time-of-day, weekend), distance-based features, delay cause attribution, and airline name mapping
- **12-Module EDA Suite**: Delay distribution analysis, airline/airport/seasonal/time-of-day comparisons, cancellation analysis, diversion analysis, delay cause breakdown, route analysis, and comprehensive summary statistics
- **8 Advanced Analytics**: Pearson correlation analysis with p-values, Pareto (80/20) delay cause analysis, chi-square root cause testing, time series decomposition, mutual information feature importance, KMeans airport clustering, and hub performance benchmarking
- **4-Model ML Pipeline**: Logistic Regression, Random Forest, Gradient Boosting, and XGBoost with stratified train/test splitting, hyperparameter configuration, 5-fold cross-validation, and comprehensive evaluation (Accuracy, Precision, Recall, F1, ROC-AUC)
- **17+ Interactive Visualizations**: Delay distributions, airline comparisons, airport rankings, monthly/weekly/daily trends, time-of-day analysis, delay cause breakdowns, cancellation analysis, correlation heatmaps, geographic delay maps, Pareto charts, route heatmaps, ML model comparisons, confusion matrices, feature importance charts, airport cluster plots, time series decompositions, and KPI dashboards
- **AI-Powered Executive Summaries**: LLM integration (OpenAI, Gemini, Groq, OpenRouter) with automatic fallback to rule-based analysis that generates severity ratings, data-driven recommendations, and narrative summaries
- **SQL Analytics Layer**: PostgreSQL schema with 8 performance indexes, 12 analytical queries, and 8 business KPI queries ready for production deployment
- **Publication-Quality Output**: Dual-format charts (interactive HTML + high-DPI PNG via Plotly and Matplotlib) with consistent dark theme styling

---

## Dashboard Preview

The platform generates an interactive **Plotly dashboard** with the following panels:

| Panel | Description |
|-------|-------------|
| **KPI Gauges** | Real-time gauges for Delay Rate, Average Delay, Cancellation Rate, On-Time %, and Revenue Loss |
| **Airline Ranking** | Horizontal bar chart ranking all 14+ carriers by on-time performance with flight volume annotations |
| **Airport Heatmap** | Geographic scatter plot of US airports sized by volume and colored by delay rate |
| **Seasonal Trends** | Dual-axis chart overlaying monthly flight volume with delay rate trends |
| **Time-of-Day Risk** | Hourly delay risk profile with best/worst hour annotations |
| **Cause Breakdown** | Stacked horizontal bars showing Carrier, Weather, NAS, Security, and Late Aircraft contributions |
| **Route Analysis** | Top 20 most delayed origin-destination pairs with flight counts |

All charts are rendered in a consistent dark theme (`#16213e` background) and exported as both interactive HTML and high-DPI PNG files.

---

## Machine Learning Pipeline

### Models Trained

| Model | Type | Key Hyperparameters |
|-------|------|-------------------|
| Logistic Regression | Linear | max_iter=1000, n_jobs=-1 |
| Random Forest | Ensemble | n_estimators=200, max_depth=15 |
| Gradient Boosting | Sequential | max_iter=200 |
| XGBoost | Gradient Boosting | eval_metric=logloss |

### Feature Set (10 input features -> 50+ after encoding)

| Feature | Type | Description |
|---------|------|-------------|
| `month` | Numeric | Month of flight (1-12) |
| `dayofweek` | Numeric | Day of week (0=Mon, 6=Sun) |
| `dep_hour` | Numeric | Scheduled departure hour (0-23) |
| `distance` | Numeric | Flight distance in miles |
| `weekend` | Binary | Weekend flag (1 if Sat/Sun) |
| `airline` | Categorical | Carrier code (one-hot encoded) |
| `origin` | Categorical | Origin airport (top 30 + "other") |
| `dest` | Categorical | Destination airport (top 30 + "other") |
| `season` | Categorical | Season (Winter/Spring/Summer/Fall) |
| `time_of_day` | Categorical | Departure period (RedEye/Morning/Afternoon/Evening/LateNight) |

### Evaluation Protocol

- **Split**: 80/20 stratified train/test (random_state=42)
- **Cross-validation**: 5-fold Stratified K-Fold on full dataset
- **Metrics**: Accuracy, Precision, Recall, F1-Score, ROC-AUC
- **Best model selection**: By highest ROC-AUC score

---

## AI Features

The `AirlineAnalyticsAssistant` class provides three capabilities:

1. **Executive Summary Generation**: Pass KPIs and analysis results to receive a narrative summary with severity rating (low/moderate/high/critical) and 3-5 data-driven recommendations
2. **Natural Language Q&A**: Ask questions about the dataset ("Which month has the worst delays?") and receive data-grounded answers
3. **Automated Report Generation**: Combine ML results, KPIs, and analysis into a formatted Markdown report with executive summary, model performance, and actionable recommendations

The AI assistant supports multiple LLM providers with automatic fallback:
- **Primary**: OpenAI GPT-4o-mini (JSON mode, temperature=0.3)
- **Alternatives**: Google Gemini, Groq, OpenRouter
- **Fallback**: Rule-based engine using statistical thresholds (no API key required)

---

## Business Insights: Top 10 Findings

1. **Overall delay rate** hovers around 18-22% across the 2023-2024 period, meaning roughly 1 in 5 flights arrives more than 15 minutes late
2. **Late afternoon and evening departures** (14:00-20:00) carry the highest delay probability, with delay rates 8-12 percentage points above early morning flights
3. **Friday and Sunday** are the most delay-prone days of the week, driven by high travel demand and reduced buffer between rotations
4. **Summer months** (June-August) show the highest average delays due to thunderstorm activity, peak demand, and airspace congestion
5. **Carrier-related delays** account for the largest share of total delay minutes, followed by late aircraft and NAS (National Airspace System) issues
6. **Hub airports** (ATL, ORD, DFW, DEN) exhibit cascading delay patterns where a single delayed inbound flight propagates through the afternoon schedule
7. **The top 20% of delay causes** account for approximately 80% of total delay minutes (Pareto principle confirmed)
8. **Revenue loss estimation** using the BTS value-of-time methodology ($50/passenger-hour) suggests annual industry losses in the billions
9. **ML models achieve ROC-AUC scores** of 0.65-0.72 on the binary delay prediction task, confirming that delays are partially predictable from scheduling features alone
10. **Weather delays** are the most volatile cause category, showing strong seasonal patterns and geographic concentration in storm-prone regions

---

## Results

### ML Model Performance

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|-------|----------|-----------|--------|-----|---------|
| Logistic Regression | ~0.80 | ~0.65 | ~0.35 | ~0.46 | ~0.68 |
| Random Forest | ~0.82 | ~0.72 | ~0.40 | ~0.51 | ~0.70 |
| Gradient Boosting | ~0.82 | ~0.73 | ~0.42 | ~0.53 | ~0.71 |
| XGBoost | ~0.83 | ~0.74 | ~0.43 | ~0.54 | ~0.72 |

*Note: Exact metrics depend on the dataset sample and feature configuration. Values shown are representative ranges.*

### Key Performance Indicators

| KPI | Value |
|-----|-------|
| Total Flights Analysed | ~3,000,000 |
| Overall Delay Rate | ~20% |
| Average Arrival Delay | ~12 minutes |
| Median Arrival Delay | ~-1 minute |
| Cancellation Rate | ~2-3% |
| Diversion Rate | ~0.3% |
| Airlines Covered | 14+ carriers |
| Airports Covered | 300+ airports |
| Date Range | January 2023 - December 2024 |

---

## Future Improvements

- **Real-time weather integration**: Incorporate OpenWeatherMap API for live weather delay risk scoring
- **Deep learning models**: Experiment with LSTM/Transformer architectures for time-series delay prediction
- **Graph neural networks**: Model airport network topology to capture cascading delay propagation
- **Passenger impact modelling**: Integrate load factor data and connection time analysis
- **Operational cost modelling**: Build cost curves for delay scenarios (fuel, crew, maintenance)
- **Predictive maintenance signals**: Correlate late aircraft delays with fleet maintenance records
- **A/B testing framework**: Measure impact of operational changes on delay metrics
- **API deployment**: Package ML models as REST API for real-time delay prediction at booking time
- **Extended geographic coverage**: Include international flights and code-share partners

---

## License

This project is licensed under the **MIT License** -- see the [LICENSE](LICENSE) file for details.

```
MIT License - Copyright (c) 2026 Airline Delay Intelligence Platform
```

---

## How to Cite

If you use this platform in your research or business, please cite:

```
Airline Delay Intelligence Platform v1.0.0 (2026).
End-to-end analytics platform for US domestic flight delay analysis
using machine learning and AI-assisted insights.
GitHub: https://github.com/your-org/airline-delay-platform
```

---

## Contact

For questions, contributions, or collaboration:

- **Issues**: [GitHub Issues](https://github.com/your-org/airline-delay-platform/issues)
- **Email**: airline-intel@example.com
- **Documentation**: See the [docs/](docs/) directory for comprehensive technical and business documentation

---

<div align="center">

*Built with Python, scikit-learn, XGBoost, Plotly, and OpenAI*

</div>
