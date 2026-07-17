"""Exploratory Data Analysis module for airline delay data."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats as sp_stats

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DELAY_THRESHOLD_MIN = 15

SEASON_MAP = {
    12: "Winter",
    1: "Winter",
    2: "Winter",
    3: "Spring",
    4: "Spring",
    5: "Spring",
    6: "Summer",
    7: "Summer",
    8: "Summer",
    9: "Fall",
    10: "Fall",
    11: "Fall",
}

TIME_OF_DAY_BINS = [-1, 5, 12, 17, 21, 24]
TIME_OF_DAY_LABELS = [
    "RedEye",
    "Morning",
    "Afternoon",
    "Evening",
    "LateNight",
]

CAUSE_COLUMNS = [
    "carrier_delay",
    "weather_delay",
    "nas_delay",
    "security_delay",
    "late_aircraft_delay",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_div(num: float, den: float) -> float:
    """Return *num / den*, or 0.0 when *den* is zero."""
    return float(num) / float(den) if den else 0.0


def _ensure_delay_flag(df: pd.DataFrame) -> pd.DataFrame:
    """Add ``is_delayed`` / ``is_cancelled`` / ``is_diverted`` booleans if missing."""
    df = df.copy()
    if "is_delayed" not in df.columns:
        df["is_delayed"] = df["arr_delay"].fillna(0) > DELAY_THRESHOLD_MIN
    if "is_cancelled" not in df.columns:
        df["is_cancelled"] = df["cancelled"].fillna(0).astype(bool)
    if "is_diverted" not in df.columns:
        df["is_diverted"] = df["diverted"].fillna(0).astype(bool)
    return df


def _add_temporal_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add month, day_of_week, season, and time_of_day columns."""
    df = df.copy()
    if "flight_date" in df.columns:
        dt = pd.to_datetime(df["flight_date"], errors="coerce")
        df["month"] = dt.dt.month
        df["day_of_week"] = dt.dt.dayofweek
        df["season"] = df["month"].map(SEASON_MAP)
    if "departure_time" in df.columns:
        dep_hour = pd.to_datetime(
            df["departure_time"], errors="coerce"
        ).dt.hour
        df["time_of_day"] = pd.cut(
            dep_hour,
            bins=TIME_OF_DAY_BINS,
            labels=TIME_OF_DAY_LABELS,
            right=True,
        )
    return df


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def delay_distribution(df: pd.DataFrame) -> dict[str, Any]:
    """Compute distribution statistics for arrival delay.

    Parameters
    ----------
    df : pd.DataFrame
        Flight data containing an ``arr_delay`` column (minutes).

    Returns
    -------
    dict
        Keys: count, mean, median, std, min, max, skew, kurtosis,
        percentiles (p10, p25, p75, p90, p95, p99),
        and percentage of positive / negative delays.
    """
    logger.info("Computing delay distribution stats")
    delays = df["arr_delay"].dropna()

    pctiles = delays.quantile([0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99])
    result: dict[str, Any] = {
        "count": int(delays.shape[0]),
        "missing": int(df["arr_delay"].isna().sum()),
        "mean": float(delays.mean()),
        "median": float(delays.median()),
        "std": float(delays.std(ddof=1)) if delays.shape[0] > 1 else 0.0,
        "min": float(delays.min()),
        "max": float(delays.max()),
        "skew": float(delays.skew()),
        "kurtosis": float(delays.kurtosis()),
        "percentiles": {
            "p10": float(pctiles.iloc[0]),
            "p25": float(pctiles.iloc[1]),
            "p50": float(pctiles.iloc[2]),
            "p75": float(pctiles.iloc[3]),
            "p90": float(pctiles.iloc[4]),
            "p95": float(pctiles.iloc[5]),
            "p99": float(pctiles.iloc[6]),
        },
        "positive_delay_pct": float((delays > 0).mean() * 100),
        "negative_delay_pct": float((delays < 0).mean() * 100),
    }
    logger.info("Delay distribution computed: mean=%.1f median=%.1f", result["mean"], result["median"])
    return result


def airline_comparison(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Per-airline delay statistics.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``airline``, ``arr_delay``, ``cancelled``, ``diverted``.

    Returns
 -------
    list[dict]
        One dict per airline with delay rate, avg delay, on-time %,
        cancellation %, and diversion %.
    """
    logger.info("Computing airline comparison")
    df = _ensure_delay_flag(df)

    grouped = df.groupby("airline", dropna=False)
    total_flights = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    cancelled = grouped["is_cancelled"].sum().rename("cancelled_count")
    diverted = grouped["is_diverted"].sum().rename("diverted_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")

    summary = (
        pd.concat([total_flights, delayed, cancelled, diverted, avg_delay], axis=1)
        .fillna(0)
    )

    results: list[dict[str, Any]] = []
    for airline, row in summary.iterrows():
        total = int(row["total_flights"])
        results.append(
            {
                "airline": airline,
                "total_flights": total,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], total) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
                "on_time_pct": round(_safe_div(total - row["delayed_count"], total) * 100, 2),
                "cancellation_pct": round(_safe_div(row["cancelled_count"], total) * 100, 2),
                "diversion_pct": round(_safe_div(row["diverted_count"], total) * 100, 2),
            }
        )

    results.sort(key=lambda r: r["delay_rate_pct"])
    logger.info("Airline comparison computed for %d airlines", len(results))
    return results


def airport_comparison(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Per-airport (origin) delay statistics.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``origin``, ``arr_delay``.

    Returns
    -------
    list[dict]
        One dict per origin airport.
    """
    logger.info("Computing airport comparison")
    df = _ensure_delay_flag(df)

    grouped = df.groupby("origin", dropna=False)
    total = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")
    std_delay = grouped["arr_delay"].std(ddof=1).rename("std_delay")

    summary = pd.concat([total, delayed, avg_delay, std_delay], axis=1).fillna(0)

    results: list[dict[str, Any]] = []
    for airport, row in summary.iterrows():
        t = int(row["total_flights"])
        results.append(
            {
                "airport": airport,
                "total_flights": t,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], t) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
                "std_delay_min": round(float(row["std_delay"]), 2),
            }
        )

    results.sort(key=lambda r: r["delay_rate_pct"], reverse=True)
    logger.info("Airport comparison computed for %d airports", len(results))
    return results


def monthly_trends(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Monthly aggregation of flight count, delay rate, and average delay.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``flight_date`` (parseable datetime) and ``arr_delay``.

    Returns
    -------
    list[dict]
        One dict per month with aggregated metrics.
    """
    logger.info("Computing monthly trends")
    df = _ensure_delay_flag(df)
    df = _add_temporal_columns(df)

    if "month" not in df.columns:
        logger.warning("Cannot compute monthly trends: no 'flight_date' column")
        return []

    grouped = df.groupby("month", dropna=False)
    total = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")

    summary = pd.concat([total, delayed, avg_delay], axis=1).fillna(0)

    results: list[dict[str, Any]] = []
    for month, row in summary.iterrows():
        t = int(row["total_flights"])
        results.append(
            {
                "month": int(month),
                "total_flights": t,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], t) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
            }
        )
    results.sort(key=lambda r: r["month"])
    logger.info("Monthly trends computed for %d months", len(results))
    return results


def weekly_trends(df: pd.DataFrame) -> list[dict[str, Any]]:
    """By day-of-week aggregation of flight metrics.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``flight_date`` and ``arr_delay``.

    Returns
    -------
    list[dict]
        One dict per day of week (0=Monday .. 6=Sunday).
    """
    logger.info("Computing weekly (day-of-week) trends")
    df = _ensure_delay_flag(df)
    df = _add_temporal_columns(df)

    if "day_of_week" not in df.columns:
        logger.warning("Cannot compute weekly trends: no 'flight_date' column")
        return []

    day_names = {
        0: "Monday",
        1: "Tuesday",
        2: "Wednesday",
        3: "Thursday",
        4: "Friday",
        5: "Saturday",
        6: "Sunday",
    }

    grouped = df.groupby("day_of_week", dropna=False)
    total = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")

    summary = pd.concat([total, delayed, avg_delay], axis=1).fillna(0)

    results: list[dict[str, Any]] = []
    for dow, row in summary.iterrows():
        t = int(row["total_flights"])
        results.append(
            {
                "day_of_week": int(dow),
                "day_name": day_names.get(int(dow), str(dow)),
                "total_flights": t,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], t) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
            }
        )
    results.sort(key=lambda r: r["day_of_week"])
    logger.info("Weekly trends computed for %d days", len(results))
    return results


def seasonal_analysis(df: pd.DataFrame) -> list[dict[str, Any]]:
    """By-season aggregation (Winter, Spring, Summer, Fall).

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``flight_date`` and ``arr_delay``.

    Returns
    -------
    list[dict]
        One dict per season.
    """
    logger.info("Computing seasonal analysis")
    df = _ensure_delay_flag(df)
    df = _add_temporal_columns(df)

    if "season" not in df.columns:
        logger.warning("Cannot compute seasonal analysis: no 'flight_date' column")
        return []

    grouped = df.groupby("season", dropna=False)
    total = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")

    summary = pd.concat([total, delayed, avg_delay], axis=1).fillna(0)

    results: list[dict[str, Any]] = []
    for season, row in summary.iterrows():
        t = int(row["total_flights"])
        results.append(
            {
                "season": season,
                "total_flights": t,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], t) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
            }
        )
    season_order = ["Winter", "Spring", "Summer", "Fall"]
    results.sort(key=lambda r: season_order.index(r["season"]) if r["season"] in season_order else 99)
    logger.info("Seasonal analysis computed for %d seasons", len(results))
    return results


def time_of_day_analysis(df: pd.DataFrame) -> list[dict[str, Any]]:
    """By time-of-day bucket aggregation.

    Buckets: RedEye (00-05), Morning (05-12), Afternoon (12-17),
    Evening (17-21), LateNight (21-24).

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``departure_time`` (parseable datetime) and ``arr_delay``.

    Returns
    -------
    list[dict]
        One dict per time-of-day bucket.
    """
    logger.info("Computing time-of-day analysis")
    df = _ensure_delay_flag(df)
    df = _add_temporal_columns(df)

    if "time_of_day" not in df.columns:
        logger.warning("Cannot compute time-of-day analysis: no 'departure_time' column")
        return []

    grouped = df.groupby("time_of_day", dropna=False)
    total = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")

    summary = pd.concat([total, delayed, avg_delay], axis=1).fillna(0)

    results: list[dict[str, Any]] = []
    for bucket, row in summary.iterrows():
        t = int(row["total_flights"])
        results.append(
            {
                "time_of_day": str(bucket),
                "total_flights": t,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], t) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
            }
        )
    order = {label: i for i, label in enumerate(TIME_OF_DAY_LABELS)}
    results.sort(key=lambda r: order.get(r["time_of_day"], 99))
    logger.info("Time-of-day analysis computed for %d buckets", len(results))
    return results


def cancellation_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Cancellation rates by airline and by reason code.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``airline``, ``cancelled``, and optionally ``cancellation_code``.

    Returns
    -------
    dict
        ``overall_rate``, ``by_airline`` (list), ``by_reason`` (list).
    """
    logger.info("Computing cancellation analysis")
    df = _ensure_delay_flag(df)

    total = len(df)
    cancelled_total = int(df["is_cancelled"].sum())
    overall_rate = round(_safe_div(cancelled_total, total) * 100, 2)

    by_airline: list[dict[str, Any]] = []
    if "airline" in df.columns:
        grouped = df.groupby("airline", dropna=False)
        air_total = grouped.size()
        air_cancelled = grouped["is_cancelled"].sum()
        for airline in air_total.index:
            t = int(air_total[airline])
            c = int(air_cancelled[airline])
            by_airline.append(
                {
                    "airline": airline,
                    "total_flights": t,
                    "cancelled_count": c,
                    "cancellation_pct": round(_safe_div(c, t) * 100, 2),
                }
            )
        by_airline.sort(key=lambda r: r["cancellation_pct"], reverse=True)

    by_reason: list[dict[str, Any]] = []
    if "cancellation_code" in df.columns:
        cancelled_df = df[df["is_cancelled"]]
        reason_counts = cancelled_df["cancellation_code"].fillna("Unknown").value_counts()
        for code, count in reason_counts.items():
            by_reason.append(
                {
                    "reason_code": str(code),
                    "count": int(count),
                    "pct_of_cancellations": round(_safe_div(count, cancelled_total) * 100, 2),
                }
            )
        by_reason.sort(key=lambda r: r["count"], reverse=True)

    result: dict[str, Any] = {
        "total_flights": total,
        "cancelled_count": cancelled_total,
        "overall_cancellation_pct": overall_rate,
        "by_airline": by_airline,
        "by_reason": by_reason,
    }
    logger.info("Cancellation analysis: overall rate %.2f%%", overall_rate)
    return result


def diversion_analysis(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Diversion rate by airline.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``airline`` and ``diverted``.

    Returns
    -------
    list[dict]
        One dict per airline with diversion stats.
    """
    logger.info("Computing diversion analysis")
    df = _ensure_delay_flag(df)

    grouped = df.groupby("airline", dropna=False)
    total = grouped.size().rename("total_flights")
    diverted = grouped["is_diverted"].sum().rename("diverted_count")

    summary = pd.concat([total, diverted], axis=1).fillna(0)

    results: list[dict[str, Any]] = []
    for airline, row in summary.iterrows():
        t = int(row["total_flights"])
        d = int(row["diverted_count"])
        results.append(
            {
                "airline": airline,
                "total_flights": t,
                "diverted_count": d,
                "diversion_pct": round(_safe_div(d, t) * 100, 2),
            }
        )
    results.sort(key=lambda r: r["diversion_pct"], reverse=True)
    logger.info("Diversion analysis computed for %d airlines", len(results))
    return results


def delay_causes(df: pd.DataFrame) -> dict[str, Any]:
    """Breakdown of delay minutes by cause.

    Parameters
    ----------
    df : pd.DataFrame
        Columns from ``CAUSE_COLUMNS`` (carrier_delay, weather_delay, nas_delay,
        security_delay, late_aircraft_delay) and optionally ``airline``.

    Returns
    -------
    dict
        ``overall`` (cause totals & percentages) and ``by_airline`` (list of dicts).
    """
    logger.info("Computing delay cause breakdown")
    present_causes = [c for c in CAUSE_COLUMNS if c in df.columns]
    if not present_causes:
        logger.warning("No delay cause columns found in dataframe")
        return {"overall": {}, "by_airline": []}

    df_work = df[present_causes].fillna(0)

    # Overall
    cause_totals = df_work.sum()
    grand_total = cause_totals.sum()
    overall: dict[str, Any] = {}
    for cause in present_causes:
        val = float(cause_totals[cause])
        overall[cause] = {
            "total_minutes": round(val, 2),
            "pct_of_total": round(_safe_div(val, grand_total) * 100, 2),
        }

    # By airline
    by_airline: list[dict[str, Any]] = []
    if "airline" in df.columns:
        grouped = df.groupby("airline", dropna=False)[present_causes].sum()
        for airline, row in grouped.iterrows():
            air_total = float(row.sum())
            airline_causes: dict[str, Any] = {"airline": airline, "total_minutes": round(air_total, 2)}
            for cause in present_causes:
                val = float(row[cause])
                airline_causes[cause] = {
                    "total_minutes": round(val, 2),
                    "pct_of_airline_total": round(_safe_div(val, air_total) * 100, 2),
                }
            by_airline.append(airline_causes)
        by_airline.sort(key=lambda r: r["total_minutes"], reverse=True)

    result: dict[str, Any] = {"overall": overall, "by_airline": by_airline}
    logger.info("Delay cause analysis complete: %d causes, %d airlines", len(present_causes), len(by_airline))
    return result


def route_analysis(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Top 20 most delayed routes (origin-destination pairs).

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``origin``, ``dest``, ``arr_delay``.

    Returns
    -------
    list[dict]
        Top 20 routes sorted by average delay descending.
    """
    logger.info("Computing route analysis")
    df = _ensure_delay_flag(df)

    grouped = df.groupby(["origin", "dest"], dropna=False)
    total = grouped.size().rename("total_flights")
    delayed = grouped["is_delayed"].sum().rename("delayed_count")
    avg_delay = grouped["arr_delay"].mean().rename("avg_delay")

    summary = pd.concat([total, delayed, avg_delay], axis=1).fillna(0)

    # Only keep routes with at least 10 flights for statistical relevance
    summary = summary[summary["total_flights"] >= 10]

    results: list[dict[str, Any]] = []
    for (origin, dest), row in summary.iterrows():
        t = int(row["total_flights"])
        results.append(
            {
                "origin": origin,
                "dest": dest,
                "route": f"{origin}-{dest}",
                "total_flights": t,
                "delayed_count": int(row["delayed_count"]),
                "delay_rate_pct": round(_safe_div(row["delayed_count"], t) * 100, 2),
                "avg_delay_min": round(float(row["avg_delay"]), 2),
            }
        )

    results.sort(key=lambda r: r["avg_delay_min"], reverse=True)
    top_20 = results[:20]
    logger.info("Route analysis complete: top 20 of %d qualifying routes", len(results))
    return top_20


def summary_stats(df: pd.DataFrame) -> dict[str, Any]:
    """One overarching summary dict with all key stats.

    Parameters
    ----------
    df : pd.DataFrame
        Full flight data.

    Returns
    -------
    dict
        Comprehensive summary combining all major metrics.
    """
    logger.info("Computing overall summary statistics")
    df = _ensure_delay_flag(df)

    total = len(df)
    delayed = int(df["is_delayed"].sum())
    cancelled = int(df["is_cancelled"].sum())
    diverted = int(df["is_diverted"].sum())
    delays = df["arr_delay"].dropna()

    summary: dict[str, Any] = {
        "total_flights": total,
        "date_range": {},
        "delay_overview": {},
        "airlines_count": int(df["airline"].nunique()) if "airline" in df.columns else 0,
        "airports_count": int(df["origin"].nunique()) if "origin" in df.columns else 0,
    }

    # Date range
    if "flight_date" in df.columns:
        dt = pd.to_datetime(df["flight_date"], errors="coerce")
        summary["date_range"] = {
            "start": str(dt.min().date()) if dt.notna().any() else None,
            "end": str(dt.max().date()) if dt.notna().any() else None,
        }

    # Delay overview
    summary["delay_overview"] = {
        "delayed_count": delayed,
        "delay_rate_pct": round(_safe_div(delayed, total) * 100, 2),
        "cancelled_count": cancelled,
        "cancellation_pct": round(_safe_div(cancelled, total) * 100, 2),
        "diverted_count": diverted,
        "diversion_pct": round(_safe_div(diverted, total) * 100, 2),
        "mean_delay_min": round(float(delays.mean()), 2) if len(delays) else 0.0,
        "median_delay_min": round(float(delays.median()), 2) if len(delays) else 0.0,
        "std_delay_min": round(float(delays.std(ddof=1)), 2) if len(delays) > 1 else 0.0,
        "on_time_pct": round(_safe_div(total - delayed, total) * 100, 2),
    }

    # Cause totals
    present_causes = [c for c in CAUSE_COLUMNS if c in df.columns]
    if present_causes:
        cause_totals = df[present_causes].fillna(0).sum()
        summary["delay_causes_total_minutes"] = {
            c: round(float(cause_totals[c]), 2) for c in present_causes
        }

    # Distance stats
    if "distance" in df.columns:
        dist = df["distance"].dropna()
        summary["distance_stats"] = {
            "mean_miles": round(float(dist.mean()), 2) if len(dist) else 0.0,
            "median_miles": round(float(dist.median()), 2) if len(dist) else 0.0,
        }

    logger.info("Summary stats computed: %d flights", total)
    return summary
