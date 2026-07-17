#!/usr/bin/env python3
"""Generate all visualizations from processed data."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.config import settings
from src.utils.logging import setup_logging
from src.data.collector import load_dataframe
from src.visualization.charts import (
    plot_delay_distribution, plot_airline_comparison, plot_airport_comparison,
    plot_monthly_trends, plot_weekly_pattern, plot_time_of_day,
    plot_delay_causes, plot_cancellation_analysis, plot_correlation_heatmap,
    plot_pareto, plot_route_heatmap, plot_kpi_dashboard,
)
from src.analysis.kpis import compute_all_kpis

def main():
    logger = setup_logging("visualizations")
    logger.info("Loading processed data...")
    df = load_dataframe("flights_processed")

    logger.info("Loading airport lookup...")
    try:
        airports = load_dataframe("airports", subdir="external")
    except FileNotFoundError:
        airports = None

    logger.info("Computing KPIs for dashboard...")
    kpis = compute_all_kpis(df)

    charts = [
        ("delay_distribution", lambda: plot_delay_distribution(df)),
        ("airline_comparison", lambda: plot_airline_comparison(df)),
        ("airport_comparison", lambda: plot_airport_comparison(df)),
        ("monthly_trends", lambda: plot_monthly_trends(df)),
        ("weekly_pattern", lambda: plot_weekly_pattern(df)),
        ("time_of_day", lambda: plot_time_of_day(df)),
        ("delay_causes", lambda: plot_delay_causes(df)),
        ("cancellation_analysis", lambda: plot_cancellation_analysis(df)),
        ("correlation_heatmap", lambda: plot_correlation_heatmap(df)),
        ("pareto", lambda: plot_pareto(df)),
        ("route_heatmap", lambda: plot_route_heatmap(df)),
        ("kpi_dashboard", lambda: plot_kpi_dashboard(kpis)),
    ]

    for name, fn in charts:
        logger.info("Generating %s...", name)
        try:
            result = fn()
            fig = result[0] if isinstance(result, tuple) else result
            logger.info("  %s generated successfully", name)
        except Exception as e:
            logger.error("  Failed to generate %s: %s", name, e)

    logger.info("All visualizations generated in %s", settings.IMAGES_DIR)

if __name__ == "__main__":
    main()
