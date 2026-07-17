"""Advanced analytics module for airline delay intelligence."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats as sp_stats

from .eda import (
    CAUSE_COLUMNS,
    DELAY_THRESHOLD_MIN,
    _safe_div,
    _ensure_delay_flag,
    _add_temporal_columns,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _numeric_delay_cols(df: pd.DataFrame) -> list[str]:
    """Return delay-related numeric columns present in the dataframe."""
    candidates = [
        "arr_delay", "dep_delay", "carrier_delay", "weather_delay",
        "nas_delay", "security_delay", "late_aircraft_delay",
        "distance", "elapsed_time", "air_time",
    ]
    return [c for c in candidates if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build a feature matrix for modelling from raw flight data."""
    from .eda import SEASON_MAP, TIME_OF_DAY_BINS, TIME_OF_DAY_LABELS  # noqa: E402

    work = df.copy()

    # Boolean columns
    for col in ("cancelled", "diverted"):
        if col in work.columns:
            work[col] = work[col].fillna(0).astype(int)

    work["is_delayed"] = (work.get("arr_delay", pd.Series(dtype=float)).fillna(0) > DELAY_THRESHOLD_MIN).astype(int)

    # Temporal
    if "flight_date" in work.columns:
        dt = pd.to_datetime(work["flight_date"], errors="coerce")
        work["month"] = dt.dt.month
        work["day_of_week"] = dt.dt.dayofweek
        work["is_weekend"] = work["day_of_week"].isin([5, 6]).astype(int)
        work["season"] = work["month"].map(SEASON_MAP)
        work["season"] = work["season"].astype("category").cat.codes

    if "departure_time" in work.columns:
        dep_hour = pd.to_datetime(work["departure_time"], errors="coerce").dt.hour
        work["dep_hour"] = dep_hour
        work["time_of_day"] = pd.cut(
            dep_hour, bins=TIME_OF_DAY_BINS, labels=TIME_OF_DAY_LABELS, right=True,
        )
        work["time_of_day"] = work["time_of_day"].astype("category").cat.codes

    # Categorical encoding
    for cat_col in ("airline", "origin", "dest"):
        if cat_col in work.columns:
            work[cat_col] = work[cat_col].astype("category").cat.codes

    return work


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def correlation_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Pearson correlation matrix for delay-related numeric columns.

    Parameters
    ----------
    df : pd.DataFrame
        Flight data.

    Returns
    -------
    dict
        ``{col1: {col2: r_value}}`` for all pairs, plus ``p_values`` in
        the same structure.
    """
    logger.info("Running correlation analysis")
    cols = _numeric_delay_cols(df)
    if len(cols) < 2:
        logger.warning("Not enough numeric columns for correlation analysis")
        return {"correlations": {}, "p_values": {}}

    subset = df[cols].dropna()
    if len(subset) < 10:
        logger.warning("Insufficient non-null rows (%d) for correlation", len(subset))
        return {"correlations": {}, "p_values": {}}

    corr_matrix = subset.corr(method="pearson")
    pval_matrix = pd.DataFrame(np.ones((len(cols), len(cols))), index=cols, columns=cols)

    for i, c1 in enumerate(cols):
        for j, c2 in enumerate(cols):
            if i != j:
                r, p = sp_stats.pearsonr(subset[c1].values, subset[c2].values)
                pval_matrix.iloc[i, j] = p

    correlations: dict[str, dict[str, float]] = {}
    p_values: dict[str, dict[str, float]] = {}
    for c1 in cols:
        correlations[c1] = {c2: round(float(corr_matrix.loc[c1, c2]), 4) for c2 in cols}
        p_values[c1] = {c2: round(float(pval_matrix.loc[c1, c2]), 6) for c2 in cols}

    logger.info("Correlation matrix computed: %d columns", len(cols))
    return {"correlations": correlations, "p_values": p_values}


def pareto_analysis(
    df: pd.DataFrame,
    cause_cols: list[str] | None = None,
    top_n: int = 5,
) -> dict[str, Any]:
    """Pareto analysis on delay causes.

    Identifies which causes contribute to 80% of total delay minutes.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain delay-cause columns.
    cause_cols : list[str], optional
        Columns to analyse. Defaults to ``CAUSE_COLUMNS``.
    top_n : int
        How many top causes to detail.

    Returns
    -------
    dict
        ``causes_ranked``, ``pareto_80pct_threshold``, ``cumulative_pct``.
    """
    logger.info("Running Pareto analysis on delay causes")
    if cause_cols is None:
        cause_cols = [c for c in CAUSE_COLUMNS if c in df.columns]
    if not cause_cols:
        return {"causes_ranked": [], "pareto_80pct_threshold": 0, "cumulative_pct": []}

    totals = df[cause_cols].fillna(0).sum().sort_values(ascending=False)
    grand_total = totals.sum()
    if grand_total == 0:
        return {"causes_ranked": [], "pareto_80pct_threshold": 0, "cumulative_pct": []}

    cumulative = totals.cumsum()
    cumulative_pct = (cumulative / grand_total * 100).round(2)

    causes_ranked: list[dict[str, Any]] = []
    for cause, total_min in totals.items():
        pct = round(float(total_min / grand_total * 100), 2)
        causes_ranked.append({
            "cause": cause,
            "total_minutes": round(float(total_min), 2),
            "pct_of_total": pct,
        })

    # Find the number of causes that hit 80%
    threshold_idx = int((cumulative_pct <= 80).sum()) + 1
    threshold_idx = min(threshold_idx, len(causes_ranked))

    cumulative_list: list[dict[str, Any]] = []
    for cause, cum in cumulative_pct.items():
        cumulative_list.append({"cause": cause, "cumulative_pct": float(cum)})

    result: dict[str, Any] = {
        "causes_ranked": causes_ranked[:top_n],
        "pareto_80pct_threshold": threshold_idx,
        "cumulative_pct": cumulative_list,
    }
    logger.info(
        "Pareto analysis: %d causes account for 80%% of delays",
        threshold_idx,
    )
    return result


def root_cause_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Identify primary delay cause per airline with chi-square test.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``airline`` and delay-cause columns.

    Returns
    -------
    dict
        ``primary_causes_by_airline`` (list), ``chi2_test`` (dict).
    """
    logger.info("Running root cause analysis with chi-square test")
    present_causes = [c for c in CAUSE_COLUMNS if c in df.columns]
    if not present_causes or "airline" not in df.columns:
        return {"primary_causes_by_airline": [], "chi2_test": {}}

    work = df[["airline"] + present_causes].dropna()
    if work.empty:
        return {"primary_causes_by_airline": [], "chi2_test": {}}

    # Primary cause = the cause with the highest delay minutes per row
    cause_matrix = work[present_causes]
    work["primary_cause"] = cause_matrix.idxmax(axis=1)

    # Primary cause by airline
    grouped = work.groupby("airline")["primary_cause"]
    primary_by_airline: list[dict[str, Any]] = []
    for airline, causes in grouped:
        counts = causes.value_counts()
        top_cause = counts.index[0] if len(counts) > 0 else None
        primary_by_airline.append(
            {
                "airline": airline,
                "primary_cause": top_cause,
                "flight_count": int(len(causes)),
                "cause_distribution": {str(k): int(v) for k, v in counts.items()},
            }
        )

    # Chi-square test of independence: airline × primary_cause
    contingency = pd.crosstab(work["airline"], work["primary_cause"])
    if contingency.shape[0] < 2 or contingency.shape[1] < 2:
        chi2_result: dict[str, Any] = {"note": "Insufficient data for chi-square test"}
    else:
        chi2, p_value, dof, expected = sp_stats.chi2_contingency(contingency)
        chi2_result = {
            "chi2_statistic": round(float(chi2), 4),
            "p_value": round(float(p_value), 8),
            "degrees_of_freedom": int(dof),
            "significant_at_005": bool(p_value < 0.05),
        }

    result: dict[str, Any] = {
        "primary_causes_by_airline": primary_by_airline,
        "chi2_test": chi2_result,
    }
    logger.info("Root cause analysis complete for %d airlines", len(primary_by_airline))
    return result


def time_series_decomposition(
    df: pd.DataFrame,
    date_col: str = "flight_date",
    value_col: str = "delay_rate",
    window: int = 7,
) -> dict[str, Any]:
    """Create weekly delay rate time series and decompose into trend/seasonal/residual.

    Uses simple moving averages for decomposition.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``date_col`` and ``arr_delay``.
    date_col : str
        Name of the date column.
    value_col : str
        Target metric name (used as label in output).
    window : int
        Window size for the moving average. Default 7 (weekly for daily data).

    Returns
    -------
    dict
        ``dates``, ``observed``, ``trend``, ``seasonal``, ``residual`` (all lists).
    """
    logger.info("Running time series decomposition (window=%d)", window)
    work = _ensure_delay_flag(df)
    work = _add_temporal_columns(work)

    if date_col not in work.columns:
        logger.warning("Date column '%s' not found", date_col)
        return {"dates": [], "observed": [], "trend": [], "seasonal": [], "residual": []}

    ts = work.copy()
    ts["_date"] = pd.to_datetime(ts[date_col], errors="coerce")
    ts = ts.dropna(subset=["_date"])

    # Compute daily delay rate
    daily = ts.groupby("_date").agg(
        total=("is_delayed", "size"),
        delayed=("is_delayed", "sum"),
    )
    daily["delay_rate"] = (daily["delayed"] / daily["total"] * 100).round(2)
    daily = daily.sort_index()

    if len(daily) < window:
        logger.warning("Not enough daily data points (%d) for window %d", len(daily), window)
        return {"dates": [], "observed": [], "trend": [], "seasonal": [], "residual": []}

    observed = daily["delay_rate"].values

    # Trend = centered moving average
    trend = pd.Series(observed).rolling(window=window, center=True, min_periods=1).mean().values

    # Seasonal = observed - trend (for weekly pattern: group by day-of-week)
    detrended = observed - trend
    daily_index = daily.index.dayofweek
    seasonal_component = np.zeros_like(detrended)
    for dow in range(7):
        mask = daily_index == dow
        if mask.any():
            mean_val = detrended[mask].mean()
            seasonal_component[mask] = mean_val

    residual = observed - trend - seasonal_component

    result: dict[str, Any] = {
        "dates": [str(d.date()) for d in daily.index],
        "observed": [round(float(v), 2) for v in observed],
        "trend": [round(float(v), 2) for v in trend],
        "seasonal": [round(float(v), 2) for v in seasonal_component],
        "residual": [round(float(v), 2) for v in residual],
        "window": window,
        "value_col": value_col,
    }
    logger.info("Time series decomposition complete: %d data points", len(observed))
    return result


def feature_importance_analysis(
    df: pd.DataFrame,
    target: str = "is_delayed",
) -> dict[str, Any]:
    """Mutual information between features and target variable.

    Uses sklearn's ``mutual_info_classif`` for categorical and continuous features.

    Parameters
    ----------
    df : pd.DataFrame
        Flight data.
    target : str
        Binary target column name. Default ``is_delayed``.

    Returns
    -------
    dict
        ``features_ranked`` (list sorted by score descending) and
        ``n_samples`` used.
    """
    logger.info("Running feature importance analysis (target=%s)", target)

    work = _prepare_features(df)

    if target not in work.columns:
        logger.warning("Target column '%s' not found after feature preparation", target)
        return {"features_ranked": [], "n_samples": 0}

    # Drop columns that leak the target
    leak_cols = {"arr_delay", "dep_delay", target, "cancelled", "diverted"}
    numeric_cols = work.select_dtypes(include=[np.number]).columns.tolist()
    feature_cols = [c for c in numeric_cols if c not in leak_cols]

    if not feature_cols:
        return {"features_ranked": [], "n_samples": 0}

    feature_matrix = work[feature_cols].fillna(0)
    target_series = work[target].fillna(0).astype(int)

    # Remove constant features
    non_constant = feature_matrix.nunique() > 1
    feature_cols = [c for c in feature_cols if non_constant.get(c, False)]
    feature_matrix = feature_matrix[feature_cols]

    if feature_matrix.empty or len(feature_matrix) < 10:
        return {"features_ranked": [], "n_samples": len(feature_matrix)}

    from sklearn.feature_selection import mutual_info_classif  # noqa: E402

    mi_scores = mutual_info_classif(
        feature_matrix.values,
        target_series.values,
        discrete_features="auto",
        random_state=42,
    )

    scored = sorted(zip(feature_cols, mi_scores), key=lambda x: x[1], reverse=True)
    features_ranked: list[dict[str, Any]] = [
        {"feature": name, "mutual_information": round(float(score), 4)}
        for name, score in scored
    ]

    result: dict[str, Any] = {
        "features_ranked": features_ranked,
        "n_samples": len(feature_matrix),
    }
    logger.info("Feature importance computed for %d features", len(features_ranked))
    return result


def airport_clustering(
    df: pd.DataFrame,
    n_clusters: int = 4,
) -> dict[str, Any]:
    """Cluster airports by delay patterns using KMeans.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``origin``, ``arr_delay``, and delay-cause columns.
    n_clusters : int
        Number of clusters. Default 4.

    Returns
    -------
    dict
        ``cluster_assignments`` (airport → cluster), ``centroids`` (list of dicts),
        ``cluster_summary`` (per-cluster stats).
    """
    logger.info("Running airport clustering (k=%d)", n_clusters)
    work = _ensure_delay_flag(df)

    if "origin" not in work.columns:
        return {"cluster_assignments": {}, "centroids": [], "cluster_summary": []}

    # Aggregate per airport
    present_causes = [c for c in CAUSE_COLUMNS if c in work.columns]
    agg_cols = {
        "arr_delay": ["mean", "std"],
        "is_delayed": "mean",
        "is_cancelled": "mean",
    }
    for c in present_causes:
        agg_cols[c] = "mean"

    if "distance" in work.columns:
        agg_cols["distance"] = "mean"

    agg = work.groupby("origin").agg(agg_cols)
    agg.columns = [
        f"{col[0]}_{col[1]}" if isinstance(col, tuple) and col[1] != "mean" else col[0]
        for col in agg.columns
    ]
    agg = agg.fillna(0)

    if len(agg) < n_clusters:
        logger.warning("Not enough airports (%d) for %d clusters", len(agg), n_clusters)
        n_clusters = max(1, len(agg))

    from sklearn.cluster import KMeans  # noqa: E402
    from sklearn.preprocessing import StandardScaler  # noqa: E402

    scaler = StandardScaler()
    scaled = scaler.fit_transform(agg.values)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(scaled)

    # Inverse transform centroids to original scale
    centroids_scaled = kmeans.cluster_centers_
    centroids_original = scaler.inverse_transform(centroids_scaled)

    feature_names = agg.columns.tolist()
    cluster_assignments: dict[str, int] = {}
    for airport, label in zip(agg.index, labels):
        cluster_assignments[str(airport)] = int(label)

    centroids_list: list[dict[str, Any]] = []
    for i in range(n_clusters):
        centroid_dict: dict[str, Any] = {"cluster": i}
        for j, fname in enumerate(feature_names):
            centroid_dict[fname] = round(float(centroids_original[i, j]), 4)
        centroids_list.append(centroid_dict)

    # Cluster summary: airports per cluster + avg metrics
    agg_with_cluster = agg.copy()
    agg_with_cluster["cluster"] = labels
    cluster_summary: list[dict[str, Any]] = []
    for c in range(n_clusters):
        cluster_airports = agg_with_cluster[agg_with_cluster["cluster"] == c]
        summary: dict[str, Any] = {
            "cluster": c,
            "airport_count": len(cluster_airports),
            "airports": sorted(cluster_airports.index.tolist()),
            "avg_delay_rate_pct": round(float(cluster_airports.get("is_delayed", pd.Series([0])).mean()) * 100, 2),
            "avg_mean_delay_min": round(float(cluster_airports.get("arr_delay", pd.Series([0])).mean()), 2),
        }
        cluster_summary.append(summary)

    result: dict[str, Any] = {
        "cluster_assignments": cluster_assignments,
        "centroids": centroids_list,
        "cluster_summary": cluster_summary,
        "n_clusters": n_clusters,
        "n_airports": len(agg),
    }
    logger.info("Airport clustering complete: %d clusters, %d airports", n_clusters, len(agg))
    return result


def hub_performance(
    df: pd.DataFrame,
    hubs: list[str] | None = None,
) -> dict[str, Any]:
    """Performance analysis of major hub airports.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``origin``, ``arr_delay``, ``airline``, ``cancelled``.
    hubs : list[str], optional
        Hub airport codes. Defaults to ATL, DFW, ORD, DEN, LAX, JFK,
        SFO, SEA, MIA, IAH.

    Returns
    -------
    dict
        ``hub_stats`` (list of per-hub dicts), ``hub_vs_non_hub`` comparison,
        ``hub_connectivity`` (number of unique destinations per hub).
    """
    if hubs is None:
        hubs = ["ATL", "DFW", "ORD", "DEN", "LAX", "JFK", "SFO", "SEA", "MIA", "IAH"]

    logger.info("Running hub performance analysis for %d hubs", len(hubs))
    work = _ensure_delay_flag(df)

    if "origin" not in work.columns:
        return {"hub_stats": [], "hub_vs_non_hub": {}, "hub_connectivity": {}}

    hub_stats: list[dict[str, Any]] = []
    hub_flights = work[work["origin"].isin(hubs)]
    non_hub_flights = work[~work["origin"].isin(hubs)]

    for hub in hubs:
        hub_data = work[work["origin"] == hub]
        if hub_data.empty:
            hub_stats.append({"hub": hub, "total_flights": 0, "note": "No data found"})
            continue

        total = len(hub_data)
        delayed = int(hub_data["is_delayed"].sum())
        cancelled = int(hub_data["is_cancelled"].sum())
        avg_delay = float(hub_data["arr_delay"].mean())

        # Airlines serving this hub
        airlines = int(hub_data["airline"].nunique()) if "airline" in hub_data.columns else 0
        # Unique destinations
        destinations = int(hub_data["dest"].nunique()) if "dest" in hub_data.columns else 0

        hub_stats.append(
            {
                "hub": hub,
                "total_flights": total,
                "delayed_count": delayed,
                "delay_rate_pct": round(_safe_div(delayed, total) * 100, 2),
                "on_time_pct": round(_safe_div(total - delayed, total) * 100, 2),
                "avg_delay_min": round(avg_delay, 2),
                "cancellation_pct": round(_safe_div(cancelled, total) * 100, 2),
                "airlines_serving": airlines,
                "unique_destinations": destinations,
            }
        )

    hub_stats.sort(key=lambda r: r.get("delay_rate_pct", 0))

    # Hub vs non-hub
    hub_total = len(hub_flights)
    hub_delayed = int(hub_flights["is_delayed"].sum()) if hub_total else 0
    non_hub_total = len(non_hub_flights)
    non_hub_delayed = int(non_hub_flights["is_delayed"].sum()) if non_hub_total else 0

    hub_vs_non_hub: dict[str, Any] = {
        "hubs": {
            "total_flights": hub_total,
            "delay_rate_pct": round(_safe_div(hub_delayed, hub_total) * 100, 2),
            "avg_delay_min": round(float(hub_flights["arr_delay"].mean()), 2) if hub_total else 0.0,
        },
        "non_hubs": {
            "total_flights": non_hub_total,
            "delay_rate_pct": round(_safe_div(non_hub_delayed, non_hub_total) * 100, 2),
            "avg_delay_min": round(float(non_hub_flights["arr_delay"].mean()), 2) if non_hub_total else 0.0,
        },
    }

    # Connectivity: unique destinations per hub
    hub_connectivity: dict[str, int] = {}
    if "dest" in work.columns:
        for hub in hubs:
            hub_data = work[work["origin"] == hub]
            hub_connectivity[hub] = int(hub_data["dest"].nunique())

    result: dict[str, Any] = {
        "hub_stats": hub_stats,
        "hub_vs_non_hub": hub_vs_non_hub,
        "hub_connectivity": hub_connectivity,
    }
    logger.info("Hub performance analysis complete: %d hubs analysed", len(hub_stats))
    return result
