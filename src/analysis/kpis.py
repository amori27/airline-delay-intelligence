"""Business KPI calculation module for airline delay intelligence."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from .eda import CAUSE_COLUMNS, DELAY_THRESHOLD_MIN, _safe_div, _ensure_delay_flag

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_AVG_LOAD_FACTOR = 0.85
DEFAULT_AVG_TICKET_PRICE = 350.0
VALUE_OF_TIME_PER_HOUR = 50.0
SEATS_DISTANCE_HEURISTIC_SLOPE = 0.012  # seats ≈ distance * slope + intercept
SEATS_DISTANCE_HEURISTIC_INTERCEPT = 120


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _estimate_seats(row: pd.Series) -> float:
    """Heuristic: estimate seats based on distance (miles).

    Formula: seats = distance * 0.012 + 120  (clamped to 60..600).
    Falls back to 150 if distance is missing.
    """
    distance = row.get("distance")
    if pd.isna(distance):
        return 150.0
    seats = float(distance) * SEATS_DISTANCE_HEURISTIC_SLOPE + SEATS_DISTANCE_HEURISTIC_INTERCEPT
    return max(60.0, min(seats, 600.0))


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def calculate_delay_rate(df: pd.DataFrame) -> dict[str, Any]:
    """Percentage of flights delayed beyond a threshold.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``arr_delay`` (minutes).

    Returns
    -------
    dict
        ``total_flights``, ``delayed_count``, ``delay_threshold_min``,
        ``delay_rate_pct``.
    """
    logger.info("Calculating delay rate (threshold=%d min)", DELAY_THRESHOLD_MIN)
    df = _ensure_delay_flag(df)
    total = len(df)
    delayed = int(df["is_delayed"].sum())

    result: dict[str, Any] = {
        "total_flights": total,
        "delayed_count": delayed,
        "delay_threshold_min": DELAY_THRESHOLD_MIN,
        "delay_rate_pct": round(_safe_div(delayed, total) * 100, 2),
    }
    logger.info("Delay rate: %.2f%%", result["delay_rate_pct"])
    return result


def calculate_avg_delay(df: pd.DataFrame) -> dict[str, Any]:
    """Mean and median arrival delay among all flights and among delayed flights.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``arr_delay``.

    Returns
    -------
    dict
        Statistics for all flights and for delayed-only subset.
    """
    logger.info("Calculating average delay metrics")
    df = _ensure_delay_flag(df)

    all_delays = df["arr_delay"].dropna()
    delayed_subset = df.loc[df["is_delayed"], "arr_delay"].dropna()

    def _stats(series: pd.Series) -> dict[str, float]:
        if series.empty:
            return {"mean": 0.0, "median": 0.0, "std": 0.0, "min": 0.0, "max": 0.0, "count": 0}
        return {
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "std": round(float(series.std(ddof=1)), 2) if len(series) > 1 else 0.0,
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
            "count": int(len(series)),
        }

    result: dict[str, Any] = {
        "all_flights": _stats(all_delays),
        "delayed_only": _stats(delayed_subset),
    }
    logger.info(
        "Avg delay (all): %.1f min, (delayed only): %.1f min",
        result["all_flights"]["mean"],
        result["delayed_only"]["mean"],
    )
    return result


def calculate_on_time_performance(
    df: pd.DataFrame,
    threshold: int = DELAY_THRESHOLD_MIN,
) -> dict[str, Any]:
    """On-time performance by airline, by airport, and overall.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``arr_delay``, ``airline``, ``origin``.
    threshold : int
        Minutes of delay that count as "not on-time". Default 15.

    Returns
    -------
    dict
        ``overall``, ``by_airline`` (list), ``by_airport`` (list).
    """
    logger.info("Calculating on-time performance (threshold=%d min)", threshold)
    df = df.copy()
    df["is_on_time"] = df["arr_delay"].fillna(0) <= threshold

    total = len(df)
    on_time_total = int(df["is_on_time"].sum())

    result: dict[str, Any] = {
        "threshold_min": threshold,
        "overall": {
            "total_flights": total,
            "on_time_count": on_time_total,
            "on_time_pct": round(_safe_div(on_time_total, total) * 100, 2),
        },
        "by_airline": [],
        "by_airport": [],
    }

    if "airline" in df.columns:
        grouped = df.groupby("airline", dropna=False)
        air_total = grouped.size()
        air_ontime = grouped["is_on_time"].sum()
        for airline in air_total.index:
            t = int(air_total[airline])
            ot = int(air_ontime[airline])
            result["by_airline"].append(
                {
                    "airline": airline,
                    "total_flights": t,
                    "on_time_count": ot,
                    "on_time_pct": round(_safe_div(ot, t) * 100, 2),
                }
            )
        result["by_airline"].sort(key=lambda r: r["on_time_pct"], reverse=True)

    if "origin" in df.columns:
        grouped = df.groupby("origin", dropna=False)
        apt_total = grouped.size()
        apt_ontime = grouped["is_on_time"].sum()
        for airport in apt_total.index:
            t = int(apt_total[airport])
            ot = int(apt_ontime[airport])
            result["by_airport"].append(
                {
                    "airport": airport,
                    "total_flights": t,
                    "on_time_count": ot,
                    "on_time_pct": round(_safe_div(ot, t) * 100, 2),
                }
            )
        result["by_airport"].sort(key=lambda r: r["on_time_pct"], reverse=True)

    logger.info("On-time performance overall: %.2f%%", result["overall"]["on_time_pct"])
    return result


def calculate_cancellation_rate(df: pd.DataFrame) -> dict[str, Any]:
    """Cancellation percentage overall and by airline.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``cancelled`` and optionally ``airline``.

    Returns
    -------
    dict
        ``overall`` and ``by_airline`` (list).
    """
    logger.info("Calculating cancellation rate")
    df = _ensure_delay_flag(df)

    total = len(df)
    cancelled = int(df["is_cancelled"].sum())

    result: dict[str, Any] = {
        "overall": {
            "total_flights": total,
            "cancelled_count": cancelled,
            "cancellation_pct": round(_safe_div(cancelled, total) * 100, 2),
        },
        "by_airline": [],
    }

    if "airline" in df.columns:
        grouped = df.groupby("airline", dropna=False)
        air_total = grouped.size()
        air_cancelled = grouped["is_cancelled"].sum()
        for airline in air_total.index:
            t = int(air_total[airline])
            c = int(air_cancelled[airline])
            result["by_airline"].append(
                {
                    "airline": airline,
                    "total_flights": t,
                    "cancelled_count": c,
                    "cancellation_pct": round(_safe_div(c, t) * 100, 2),
                }
            )
        result["by_airline"].sort(key=lambda r: r["cancellation_pct"], reverse=True)

    logger.info("Cancellation rate overall: %.2f%%", result["overall"]["cancellation_pct"])
    return result


def calculate_passenger_delay_hours(
    df: pd.DataFrame,
    avg_load_factor: float = DEFAULT_AVG_LOAD_FACTOR,
) -> dict[str, Any]:
    """Estimate total passenger-delay-hours.

    Formula::

        estimated_passengers = seats_estimate * avg_load_factor
        passenger_delay_hours = sum(arr_delay_min * estimated_passengers) / 60

    Seats are estimated with a distance-based heuristic when ``seats``
    is not present in the dataframe.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``arr_delay``.  Optionally ``distance`` or ``seats``.
    avg_load_factor : float
        Average seat-load factor (0-1). Default 0.85.

    Returns
    -------
    dict
        Total passenger-delay-hours, average per-flight, and breakdown
        stats.
    """
    logger.info("Estimating passenger delay hours (load_factor=%.2f)", avg_load_factor)
    df = _ensure_delay_flag(df)

    work = df[["arr_delay", "distance"]].copy() if "distance" in df.columns else df[["arr_delay"]].copy()
    work["arr_delay"] = work["arr_delay"].fillna(0)

    if "seats" in df.columns:
        work["seats"] = df["seats"].fillna(df["seats"].median())
    else:
        work["seats"] = df.apply(_estimate_seats, axis=1)

    work["est_passengers"] = work["seats"] * avg_load_factor
    work["passenger_delay_min"] = work["arr_delay"] * work["est_passengers"]
    work["passenger_delay_hours"] = work["passenger_delay_min"] / 60.0

    total_hours = float(work["passenger_delay_hours"].sum())
    flight_count = len(work)
    avg_per_flight = total_hours / flight_count if flight_count else 0.0

    # Only delayed flights contribute meaningful delay hours
    delayed_mask = work["arr_delay"] > DELAY_THRESHOLD_MIN
    delayed_hours = float(work.loc[delayed_mask, "passenger_delay_hours"].sum())

    result: dict[str, Any] = {
        "total_passenger_delay_hours": round(total_hours, 2),
        "total_passenger_delay_hours_delayed_only": round(delayed_hours, 2),
        "avg_hours_per_flight": round(avg_per_flight, 2),
        "total_flights": flight_count,
        "avg_load_factor": avg_load_factor,
        "est_total_passengers": round(float(work["est_passengers"].sum()), 0),
    }
    logger.info("Estimated total passenger delay hours: %.1f", total_hours)
    return result


def calculate_revenue_loss(
    df: pd.DataFrame,
    avg_ticket_price: float = DEFAULT_AVG_TICKET_PRICE,
) -> dict[str, Any]:
    """Estimated revenue loss from delays.

    Revenue loss = passenger_delay_hours * value_of_time ($50/hr).

    Parameters
    ----------
    df : pd.DataFrame
        Flight data.
    avg_ticket_price : float
        Average ticket price in USD (used for reference, not directly in loss calc).

    Returns
    -------
    dict
        Revenue loss estimates.
    """
    logger.info("Calculating estimated revenue loss (avg_ticket=$%.0f)", avg_ticket_price)
    delay_hours = calculate_passenger_delay_hours(df)
    total_hours = delay_hours["total_passenger_delay_hours"]
    delayed_only_hours = delay_hours["total_passenger_delay_hours_delayed_only"]

    result: dict[str, Any] = {
        "total_revenue_loss_usd": round(total_hours * VALUE_OF_TIME_PER_HOUR, 2),
        "delayed_only_revenue_loss_usd": round(delayed_only_hours * VALUE_OF_TIME_PER_HOUR, 2),
        "value_of_time_per_hour": VALUE_OF_TIME_PER_HOUR,
        "avg_ticket_price": avg_ticket_price,
        "total_passenger_delay_hours": total_hours,
        "total_passenger_delay_hours_delayed_only": delayed_only_hours,
    }
    logger.info(
        "Estimated revenue loss (total): $%.0f, (delayed only): $%.0f",
        result["total_revenue_loss_usd"],
        result["delayed_only_revenue_loss_usd"],
    )
    return result


def rank_airlines(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Rank airlines by on-time %, delay rate, avg delay, and cancellation rate.

    A composite score (lower is better) is computed from normalised ranks
    of each metric.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``airline``, ``arr_delay``, ``cancelled``.

    Returns
    -------
    list[dict]
        Airlines with individual metrics, composite score, and rank.
    """
    logger.info("Ranking airlines")
    df = _ensure_delay_flag(df)

    grouped = df.groupby("airline", dropna=False)
    air_total = grouped.size()
    air_delayed = grouped["is_delayed"].sum()
    air_cancelled = grouped["is_cancelled"].sum()
    air_avg_delay = grouped["arr_delay"].mean()

    records: list[dict[str, Any]] = []
    for airline in air_total.index:
        t = int(air_total[airline])
        records.append(
            {
                "airline": airline,
                "total_flights": t,
                "on_time_pct": round(_safe_div(t - air_delayed[airline], t) * 100, 2),
                "delay_rate_pct": round(_safe_div(air_delayed[airline], t) * 100, 2),
                "avg_delay_min": round(float(air_avg_delay.get(airline, 0) or 0), 2),
                "cancellation_pct": round(_safe_div(air_cancelled[airline], t) * 100, 2),
            }
        )

    if not records:
        return []

    # Composite score: lower rank = better.  Use average rank across metrics.
    n = len(records)
    metrics_for_ranking = [
        ("on_time_pct", False),      # higher is better → ascending rank
        ("delay_rate_pct", True),     # lower is better  → ascending rank
        ("avg_delay_min", True),      # lower is better
        ("cancellation_pct", True),   # lower is better
    ]

    for metric_name, ascending in metrics_for_ranking:
        sorted_idx = sorted(range(n), key=lambda i: records[i][metric_name], reverse=not ascending)
        for rank_pos, idx in enumerate(sorted_idx):
            records[idx][f"{metric_name}_rank"] = rank_pos + 1

    for rec in records:
        rank_values = [rec[f"{m}_rank"] for m, _ in metrics_for_ranking]
        rec["composite_score"] = round(sum(rank_values) / len(rank_values), 2)

    records.sort(key=lambda r: r["composite_score"])

    for i, rec in enumerate(records):
        rec["rank"] = i + 1
        # Clean up internal rank keys
        for m, _ in metrics_for_ranking:
            rec.pop(f"{m}_rank", None)

    logger.info("Airline ranking complete: %d airlines", len(records))
    return records


def rank_airports(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Rank airports by on-time % and delay rate.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``origin``, ``arr_delay``.

    Returns
    -------
    list[dict]
        Airports with metrics, composite score, and rank.
    """
    logger.info("Ranking airports by delay performance")
    df = _ensure_delay_flag(df)

    grouped = df.groupby("origin", dropna=False)
    apt_total = grouped.size()
    apt_delayed = grouped["is_delayed"].sum()
    apt_avg_delay = grouped["arr_delay"].mean()

    records: list[dict[str, Any]] = []
    for airport in apt_total.index:
        t = int(apt_total[airport])
        records.append(
            {
                "airport": airport,
                "total_flights": t,
                "on_time_pct": round(_safe_div(t - apt_delayed[airport], t) * 100, 2),
                "delay_rate_pct": round(_safe_div(apt_delayed[airport], t) * 100, 2),
                "avg_delay_min": round(float(apt_avg_delay.get(airport, 0) or 0), 2),
            }
        )

    if not records:
        return []

    n = len(records)
    for metric_name, reverse in [("on_time_pct", True), ("delay_rate_pct", False)]:
        sorted_idx = sorted(range(n), key=lambda i: records[i][metric_name], reverse=reverse)
        for rank_pos, idx in enumerate(sorted_idx):
            records[idx][f"{metric_name}_rank"] = rank_pos + 1

    for rec in records:
        rec["composite_score"] = round(
            (rec["on_time_pct_rank"] + rec["delay_rate_pct_rank"]) / 2, 2
        )

    records.sort(key=lambda r: r["composite_score"])

    for i, rec in enumerate(records):
        rec["rank"] = i + 1
        rec.pop("on_time_pct_rank", None)
        rec.pop("delay_rate_pct_rank", None)

    logger.info("Airport ranking complete: %d airports", len(records))
    return records


def compute_all_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Aggregate all KPIs into one dictionary.

    Parameters
    ----------
    df : pd.DataFrame
        Full flight dataset.

    Returns
    -------
    dict
        All KPI sub-dicts merged into a single result.
    """
    logger.info("Computing all KPIs")
    result: dict[str, Any] = {
        "delay_rate": calculate_delay_rate(df),
        "avg_delay": calculate_avg_delay(df),
        "on_time_performance": calculate_on_time_performance(df),
        "cancellation_rate": calculate_cancellation_rate(df),
        "passenger_delay_hours": calculate_passenger_delay_hours(df),
        "revenue_loss": calculate_revenue_loss(df),
        "airline_rankings": rank_airlines(df),
        "airport_rankings": rank_airports(df),
    }
    logger.info("All KPIs computed successfully")
    return result
