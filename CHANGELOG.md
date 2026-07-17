# Changelog

All notable changes to the Airline Delay Intelligence Platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-07-18

### Added

#### Core Data Pipeline
- `src/data/collector.py` -- BTS On-Time Performance data downloader with parallel thread pool execution
- `src/data/collector.py` -- 7-column composite key deduplication for BTS data
- `src/data/processor.py` -- Type coercion engine covering 7 column groups (dates, times, delays, distances, integers, booleans, cancellation codes)
- `src/data/processor.py` -- Outlier removal via quantile-based bounds (0.5th--99.5th percentile)
- `src/data/processor.py` -- Feature engineering with 17 derived features (temporal, delay breakdown, distance metrics, airline names)

#### Machine Learning
- `src/ml/pipeline.py` -- 4-model classification pipeline (Logistic Regression, Random Forest, Gradient Boosting, XGBoost)
- `src/ml/pipeline.py` -- 5-fold Stratified K-Fold cross-validation with ROC-AUC scoring
- `src/ml/pipeline.py` -- 10-feature model (4 numeric, 1 binary, 5 categorical) with ColumnTransformer preprocessing
- `src/ml/pipeline.py` -- Top-30 airport frequency filter limiting one-hot dimensionality
- `src/ml/pipeline.py` -- StandardScaler + OneHotEncoder + passthrough preprocessing pipeline
- `src/ml/pipeline.py` -- Feature importance extraction for all model types

#### Analysis
- `src/analysis/kpis.py` -- 8 KPI functions covering overall statistics, airline ranking, airport performance, delay causes, cancellations, hub analysis, and cost estimation
- `src/analysis/kpis.py` -- Revenue loss model using $50/passenger-hour industry estimate
- `src/analysis/kpis.py` -- Passenger volume heuristic based on 31 aircraft type seat capacities
- `src/analysis/eda.py` -- 12 exploratory data analysis functions (delay distribution, airline/airport performance, temporal patterns, distance analysis, route analysis, delay cause breakdown, correlation heatmap, hub comparison, long-haul vs. short-haul)
- `src/analysis/advanced.py` -- 8 advanced analytics (delay cause correlation, Pareto analysis, Chi-Square test, delayed flight clustering, hub performance comparison, airline efficiency metrics, delay cascade analysis, seasonal decomposition)

#### Visualization
- `src/visualization/charts.py` -- 17 chart functions across 4 categories: delay analysis (5), airline performance (5), airport performance (4), time analysis (3)
- `src/visualization/charts.py` -- Consistent dark theme (`seaborn-v0_8-darkgrid`) with professional colour palette
- `src/visualization/charts.py` -- 16:9 aspect ratio and high-DPI output for all figures

#### AI Integration
- `src/ai/assistant.py` -- Multi-provider LLM support (OpenAI GPT-4o-mini, Google Gemini, Groq Llama, OpenRouter)
- `src/ai/assistant.py` -- JSON output mode with temperature=0.3 for deterministic analysis
- `src/ai/assistant.py` -- Rule-based fallback engine with threshold-based recommendations (no API key required)
- `src/ai/assistant.py` -- Prompt engineering with Fortune 500 consultant persona and data-grounded guardrails
- `src/ai/assistant.py` -- Structured context builder converting KPI dictionaries to formatted prompts

#### Database
- `sql/create_schema.sql` -- PostgreSQL flights table with 52 columns and 8 performance indexes
- `sql/analysis.sql` -- 12 analytical SQL queries covering delay statistics, airline performance, airport performance, temporal trends, delay causes, route analysis, and seasonal patterns
- `sql/business_kpis.sql` -- 8 business KPI SQL queries (overall metrics, airline KPIs, airport KPIs, hub analysis, cancellation analysis, hourly analysis, route profitability, trend analysis)

#### Infrastructure
- `src/utils/config.py` -- Centralized Settings class with Pydantic BaseSettings for all configuration
- `src/utils/config.py` -- Path management (DATA_DIR, SQL_DIR, DOCS_DIR, CHARTS_DIR)
- `src/utils/config.py` -- Environment variable loading for API keys (OPENAI_API_KEY, GEMINI_API_KEY, GROQ_API_KEY)
- `src/utils/config.py` -- AI provider preference priority chain (OpenAI -> Gemini -> Groq -> OpenRouter)
- `requirements.txt` -- 15 pinned dependencies (pandas>=2.2.0, numpy>=1.26.0, scikit-learn>=1.6.0, xgboost>=2.1.0, matplotlib>=3.8.0, seaborn>=0.13.0, plotly>=5.24.0, streamlit>=1.40.0, openai>=1.50.0, google-generativeai>=0.8.0, groq>=0.11.0, psycopg2-binary>=2.9.9, python-dotenv>=1.0.1, requests>=2.32.0, pydantic-settings>=2.0.0)
- `.env.example` -- Environment variable template with provider documentation

#### Documentation
- `README.md` -- Comprehensive project README with ASCII architecture diagram, tech stack badges, installation guide, project structure, ML pipeline explanation, AI integration details, performance metrics, and roadmap
- `docs/executive_summary.md` -- 2-3 page executive summary with key findings, 5 strategic recommendations, and financial impact projections
- `docs/business_report.md` -- 3-5 page business report with airline/airport ranking tables, temporal patterns, financial analysis, and 16+ actionable recommendations across 4 categories
- `docs/technical_report.md` -- 5+ page technical report with architecture diagram, data pipeline, methodology, ML pipeline, AI integration, and limitations
- `docs/data_dictionary.md` -- Complete column-level data dictionary covering raw BTS columns, processed columns, engineered features, lookup tables, ML features, cancellation codes, and delay categories
- `docs/architecture.md` -- Full system architecture documentation with component descriptions and data flow diagrams
- `docs/methodology.md` -- Complete methodology documentation covering data collection, cleaning, feature engineering, ML training, AI integration, and SQL queries
- `docs/limitations.md` -- Comprehensive limitations document covering data, feature engineering, ML, visualization, AI, infrastructure, analysis, and compliance limitations with planned mitigations
- `LICENSE` -- MIT License (Copyright 2026)

### Data Sources
- BTS On-Time Performance (1987--present) -- 24 months, ~3 million flight records
- Airport Codes dataset -- US airports with IATA codes and geographic coordinates
- Airline carrier code lookup -- 16 US carrier mappings

### Models Trained
- Logistic Regression -- fast, interpretable baseline
- Random Forest (200 trees, max depth 15) -- robust ensemble with feature importance
- Gradient Boosting (200 iterations) -- sequential boosting for high performance
- XGBoost (logloss optimisation) -- industry-standard gradient boosted implementation

### Evaluation Metrics
- Accuracy, Precision, Recall, F1 Score, ROC-AUC on held-out test set
- 5-fold Stratified Cross-Validation on best model
- Confusion matrices for all four models
- Feature importance analysis (top 15 features)

---

## [Unreleased]

### Planned -- v1.1
- [ ] Time-based train/test split (eliminate temporal leakage)
- [ ] NOAA weather data integration (precipitation, visibility, wind, temperature)
- [ ] SMOTE oversampling for class imbalance mitigation
- [ ] Regression model for delay minute prediction
- [ ] Threshold optimisation for binary classification

### Planned -- v1.2
- [ ] Interactive Plotly/Dash dashboards
- [ ] Geographic route visualisation with Folium/Mapbox
- [ ] FastAPI REST API wrapper
- [ ] Docker containerisation
- [ ] Streamlit-based analyst workbench

### Planned -- v2.0
- [ ] Real-time prediction pipeline (FlightAware, FlightRadar24)
- [ ] FAA OPSNET air traffic control data integration
- [ ] Distributed training with Dask-ML / Spark MLlib
- [ ] Prescriptive analytics engine with simulation
- [ ] Connection pooling and query caching (Redis)
- [ ] CI/CD pipeline with GitHub Actions
- [ ] Passenger Origin-Destination Survey integration

### Planned -- v3.0
- [ ] Streaming architecture (Kafka + Flink)
- [ ] Live delay monitoring dashboard
- [ ] Automated operational recommendations
- [ ] Multi-language documentation (Spanish, Mandarin)
