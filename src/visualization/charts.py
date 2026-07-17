"""
Publication-quality charting module for airline delay analytics.

Every chart answers a specific business question and is saved to disk
as both high-DPI PNG and interactive HTML.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import seaborn as sns
from plotly.subplots import make_subplots

from src.utils.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Plotly defaults
# ---------------------------------------------------------------------------
pio.kaleido.scope.default_format = "png"
pio.kaleido.scope.default_width = 1200
pio.kaleido.scope.default_height = 700

# ---------------------------------------------------------------------------
# Color palette constants
# ---------------------------------------------------------------------------
PLOTLY_TEMPLATE = "plotly_dark"
MPL_STYLE = "seaborn-v0_8-darkgrid"
VIRIDIS = px.colors.sample_colorscale(
    "viridis", [i / 9 for i in range(10)]
)
CORPORATE_PALETTE = [
    "#003f5c", "#2f4b7c", "#665191", "#a05195",
    "#d45087", "#f95d6a", "#ff7c43", "#ffa600",
]
DELAY_COLORSCALE = [
    [0.0, "#2ecc71"],
    [0.25, "#f1c40f"],
    [0.5, "#e67e22"],
    [0.75, "#e74c3c"],
    [1.0, "#8e44ad"],
]
AIRLINE_COLORS = px.colors.qualitative.D3

MONTH_NAMES = [
    "", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

DELAY_CAUSE_LABELS = {
    "carrierdelay": "Carrier",
    "weatherdelay": "Weather",
    "nasdelay": "NAS",
    "securitydelay": "Security",
    "lateaircraftdelay": "Late Aircraft",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def save_figure(
    fig: Union[go.Figure, plt.Figure],
    name: str,
    subdir: str = "",
) -> None:
    """Persist a figure as PNG and (for Plotly) interactive HTML."""
    out_dir = settings.IMAGES_DIR / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{name}.png"
    html_path = out_dir / f"{name}.html"

    is_plotly = isinstance(fig, go.Figure)
    try:
        if is_plotly:
            fig.write_image(str(png_path), scale=2)
        else:
            fig.savefig(str(png_path), dpi=150, bbox_inches="tight",
                        facecolor=fig.get_facecolor())
    except Exception as exc:
        logger.warning("PNG save failed for %s: %s", name, exc)

    try:
        if is_plotly:
            fig.write_html(str(html_path))
    except Exception as exc:
        logger.warning("HTML save failed for %s: %s", name, exc)

    logger.info("Saved chart %s → %s", name, out_dir)


def _apply_plotly_theme(fig: go.Figure, title: str) -> go.Figure:
    """Apply consistent dark theme, sizing, and title."""
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title=dict(text=title, x=0.5, font=dict(size=18)),
        font=dict(family="Inter, Roboto, sans-serif", size=12),
        legend=dict(
            bgcolor="rgba(0,0,0,0)", font=dict(size=11),
            orientation="h", yanchor="bottom", y=1.02,
            xanchor="right", x=1,
        ),
        margin=dict(l=60, r=30, t=80, b=50),
        plot_bgcolor="#1a1a2e",
        paper_bgcolor="#16213e",
    )
    return fig


def _ensure_columns(df: pd.DataFrame, required: List[str]) -> pd.DataFrame:
    """Return df filtered to rows where all *required* columns are present."""
    missing = [c for c in required if c not in df.columns]
    if missing:
        logger.warning("Missing columns %s – returning empty frame", missing)
        return df.head(0)
    return df.dropna(subset=required)


# ===========================================================================
# 1. Delay distribution
# ===========================================================================

def plot_delay_distribution(
    df: pd.DataFrame,
) -> Tuple[go.Figure, plt.Figure]:
    """Histogram + KDE of arrival delay with marked percentiles.

    Business question: What does the delay distribution look like and
    where are the key thresholds?
    """
    data = _ensure_columns(df, ["arr_delay"])
    if data.empty:
        logger.warning("plot_delay_distribution: no data")
        go_fig = go.Figure()
        mpl_fig, _ = plt.subplots()
        return go_fig, mpl_fig

    delays = data["arr_delay"].clip(-60, 300)

    # --- Plotly ---
    go_fig = go.Figure()
    go_fig.add_trace(go.Histogram(
        x=delays, nbinsx=120, name="Flights",
        marker_color="#636efa", opacity=0.7,
        histnorm="probability density",
    ))

    percentiles = {"0 min (On-time)": 0, "15 min": 15, "60 min": 60}
    colors = ["#2ecc71", "#f1c40f", "#e74c3c"]
    for label, val in percentiles.items():
        go_fig.add_vline(
            x=val, line_dash="dash", line_color=colors[list(percentiles.keys()).index(label)],
            annotation_text=label, annotation_position="top right",
            annotation_font_size=11,
        )

    go_fig.update_layout(
        xaxis_title="Arrival Delay (minutes)",
        yaxis_title="Density",
        bargap=0.05,
    )
    _apply_plotly_theme(go_fig, "Arrival Delay Distribution")
    save_figure(go_fig, "delay_distribution", "analysis")

    # --- Matplotlib ---
    mpl_fig, ax = plt.subplots(figsize=(10, 5))
    mpl_fig.set_facecolor("#1a1a2e")
    ax.set_facecolor("#1a1a2e")
    ax.hist(delays, bins=120, density=True, alpha=0.65,
            color="#636efa", edgecolor="none")

    try:
        import scipy.stats as stats
        kde_x = np.linspace(-60, 300, 500)
        kde = stats.gaussian_kde(delays)
        ax.plot(kde_x, kde(kde_x), color="#ff7f0e", lw=2, label="KDE")
    except ImportError:
        logger.debug("scipy not available – skipping KDE overlay")

    for label, val in percentiles.items():
        ax.axvline(val, ls="--", lw=1.5,
                   color=colors[list(percentiles.keys()).index(label)],
                   label=label)

    ax.set_xlabel("Arrival Delay (minutes)", color="white")
    ax.set_ylabel("Density", color="white")
    ax.set_title("Arrival Delay Distribution", color="white", fontsize=16)
    ax.legend(facecolor="#16213e", edgecolor="gray", labelcolor="white")
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_edgecolor("gray")

    save_figure(mpl_fig, "delay_distribution", "analysis")
    plt.close(mpl_fig)

    return go_fig, mpl_fig


# ===========================================================================
# 2. Airline comparison
# ===========================================================================

def plot_airline_comparison(df: pd.DataFrame) -> go.Figure:
    """Horizontal bar of delay rate by airline.

    Business question: Which airlines are most/least reliable?
    """
    data = _ensure_columns(df, ["airline", "is_delayed"])
    if data.empty:
        return go.Figure()

    stats = (
        data.groupby("airline", as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
            avg_delay=("arr_delay", "mean") if "arr_delay" in data.columns else ("is_delayed", "mean"),
        )
        .sort_values("delay_rate", ascending=True)
    )

    stats["delay_pct"] = (stats["delay_rate"] * 100).round(1)

    if "airline_name" in data.columns:
        name_map = data.drop_duplicates("airline").set_index("airline")["airline_name"].to_dict()
        stats["airline_label"] = stats["airline"].map(name_map).fillna(stats["airline"])
    else:
        stats["airline_label"] = stats["airline"]

    max_rate = stats["delay_pct"].max()
    colors = [
        "#2ecc71" if v < max_rate * 0.33
        else "#f1c40f" if v < max_rate * 0.66
        else "#e74c3c"
        for v in stats["delay_pct"]
    ]

    fig = go.Figure(go.Bar(
        y=stats["airline_label"],
        x=stats["delay_pct"],
        orientation="h",
        marker_color=colors,
        text=stats.apply(
            lambda r: f'{r["delay_pct"]:.1f}%  (n={r["total_flights"]:,})', axis=1
        ),
        textposition="outside",
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Delay rate: %{x:.1f}%<br>"
            "<extra></extra>"
        ),
    ))

    fig.update_layout(
        xaxis_title="Delay Rate (%)",
        yaxis_title="",
        yaxis=dict(tickfont=dict(size=11)),
    )
    _apply_plotly_theme(fig, "On-Time Performance by Airline")
    save_figure(fig, "airline_comparison", "analysis")
    return fig


# ===========================================================================
# 3. Airport comparison
# ===========================================================================

def plot_airport_comparison(
    df: pd.DataFrame, top_n: int = 20,
) -> go.Figure:
    """Bar chart of delay rate by origin airport.

    Business question: Which airports have the worst on-time performance?
    """
    data = _ensure_columns(df, ["origin", "is_delayed"])
    if data.empty:
        return go.Figure()

    stats = (
        data.groupby("origin", as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
        )
        .query("total_flights >= 100")
        .sort_values("delay_rate", ascending=False)
        .head(top_n)
    )
    stats["delay_pct"] = (stats["delay_rate"] * 100).round(1)
    stats = stats.sort_values("delay_pct", ascending=True)

    fig = go.Figure(go.Bar(
        x=stats["delay_pct"],
        y=stats["origin"],
        orientation="h",
        marker=dict(
            color=stats["delay_pct"],
            colorscale="RdYlGn_r",
            showscale=True,
            colorbar=dict(title="Delay %"),
        ),
        text=stats.apply(
            lambda r: f'{r["delay_pct"]:.1f}%  (n={int(r["total_flights"]):,})',
            axis=1,
        ),
        textposition="outside",
        hovertemplate=(
            "<b>%{y}</b><br>Delay rate: %{x:.1f}%<br>"
            "Flights: %{customdata:,}<extra></extra>"
        ),
        customdata=stats["total_flights"],
    ))

    fig.update_layout(
        xaxis_title="Delay Rate (%)",
        yaxis_title="Origin Airport",
    )
    _apply_plotly_theme(fig, f"Top {top_n} Airports by Delay Rate")
    save_figure(fig, "airport_comparison", "analysis")
    return fig


# ===========================================================================
# 4. Monthly trends
# ===========================================================================

def plot_monthly_trends(df: pd.DataFrame) -> go.Figure:
    """Line chart of flight volume + delay rate over months.

    Business question: How do delays vary seasonally throughout the year?
    """
    data = _ensure_columns(df, ["month", "is_delayed"])
    if data.empty:
        return go.Figure()

    monthly = (
        data.groupby("month", as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
        )
        .sort_values("month")
    )
    monthly["delay_pct"] = (monthly["delay_rate"] * 100).round(1)
    monthly["month_label"] = monthly["month"].map(
        lambda m: MONTH_NAMES[int(m)] if 1 <= int(m) <= 12 else str(m)
    )

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(go.Bar(
        x=monthly["month_label"],
        y=monthly["total_flights"],
        name="Flight Volume",
        marker_color="#636efa",
        opacity=0.5,
        hovertemplate="Flights: %{y:,}<extra></extra>",
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=monthly["month_label"],
        y=monthly["delay_pct"],
        name="Delay Rate (%)",
        mode="lines+markers",
        line=dict(color="#ef553b", width=3),
        marker=dict(size=9),
        hovertemplate="Delay rate: %{y:.1f}%<extra></extra>",
    ), secondary_y=True)

    fig.update_yaxes(title_text="Flight Volume", secondary_y=False)
    fig.update_yaxes(title_text="Delay Rate (%)", secondary_y=True)
    fig.update_layout(xaxis_title="Month")
    _apply_plotly_theme(fig, "Seasonal Trends: Flight Volume vs Delay Rate")
    save_figure(fig, "monthly_trends", "analysis")
    return fig


# ===========================================================================
# 5. Weekly pattern
# ===========================================================================

def plot_weekly_pattern(df: pd.DataFrame) -> go.Figure:
    """Bar chart by day of week.

    Business question: Are certain days of the week more prone to delays?
    """
    data = _ensure_columns(df, ["dayofweek", "is_delayed"])
    if data.empty:
        return go.Figure()

    stats = (
        data.groupby("dayofweek", as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
        )
        .sort_values("dayofweek")
    )
    stats["delay_pct"] = (stats["delay_rate"] * 100).round(1)
    stats["day_label"] = stats["dayofweek"].map(lambda d: DAY_NAMES[int(d)])

    colors = [
        "#2ecc71" if v == stats["delay_pct"].min()
        else "#e74c3c" if v == stats["delay_pct"].max()
        else "#636efa"
        for v in stats["delay_pct"]
    ]

    fig = go.Figure(go.Bar(
        x=stats["day_label"],
        y=stats["delay_pct"],
        marker_color=colors,
        text=stats["delay_pct"].apply(lambda v: f"{v:.1f}%"),
        textposition="outside",
        hovertemplate=(
            "<b>%{x}</b><br>Delay rate: %{y:.1f}%<br>"
            "Flights: %{customdata:,}<extra></extra>"
        ),
        customdata=stats["total_flights"],
    ))

    fig.update_layout(
        xaxis_title="Day of Week",
        yaxis_title="Delay Rate (%)",
        yaxis=dict(range=[0, stats["delay_pct"].max() * 1.2]),
    )
    _apply_plotly_theme(fig, "Delay Rate by Day of Week")
    save_figure(fig, "weekly_pattern", "analysis")
    return fig


# ===========================================================================
# 6. Time of day
# ===========================================================================

def plot_time_of_day(df: pd.DataFrame) -> go.Figure:
    """Bar/line chart by scheduled departure hour.

    Business question: What time of day should I fly to minimize delay risk?
    """
    data = _ensure_columns(df, ["dep_hour", "is_delayed"])
    if data.empty:
        return go.Figure()

    stats = (
        data.groupby("dep_hour", as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
        )
        .sort_values("dep_hour")
    )
    stats["delay_pct"] = (stats["delay_rate"] * 100).round(1)

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(go.Bar(
        x=stats["dep_hour"],
        y=stats["total_flights"],
        name="Flight Volume",
        marker_color="#636efa",
        opacity=0.45,
        hovertemplate="Flights: %{y:,}<extra></extra>",
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=stats["dep_hour"],
        y=stats["delay_pct"],
        name="Delay Rate (%)",
        mode="lines+markers",
        line=dict(color="#ef553b", width=3),
        marker=dict(size=8),
        fill="tozeroy",
        fillcolor="rgba(239,85,59,0.12)",
        hovertemplate="Delay rate: %{y:.1f}%<extra></extra>",
    ), secondary_y=True)

    best_hour = int(stats.loc[stats["delay_pct"].idxmin(), "dep_hour"])
    worst_hour = int(stats.loc[stats["delay_pct"].idxmax(), "dep_hour"])
    fig.add_annotation(
        x=best_hour, y=stats.loc[stats["dep_hour"] == best_hour, "delay_pct"].values[0],
        text="✓ Best hour", showarrow=True, arrowhead=2,
        font=dict(color="#2ecc71", size=12), arrowcolor="#2ecc71",
        ax=0, ay=-40,
    )
    fig.add_annotation(
        x=worst_hour, y=stats.loc[stats["dep_hour"] == worst_hour, "delay_pct"].values[0],
        text="✗ Worst hour", showarrow=True, arrowhead=2,
        font=dict(color="#e74c3c", size=12), arrowcolor="#e74c3c",
        ax=0, ay=40,
    )

    fig.update_yaxes(title_text="Flight Volume", secondary_y=False)
    fig.update_yaxes(title_text="Delay Rate (%)", secondary_y=True)
    fig.update_layout(
        xaxis_title="Scheduled Departure Hour",
        xaxis=dict(dtick=1),
    )
    _apply_plotly_theme(fig, "Delay Risk by Time of Day")
    save_figure(fig, "time_of_day", "analysis")
    return fig


# ===========================================================================
# 7. Delay causes
# ===========================================================================

def plot_delay_causes(df: pd.DataFrame) -> go.Figure:
    """Stacked bar of delay cause breakdown by airline.

    Business question: What causes delays for each airline?
    """
    cause_cols = [
        c for c in ["carrierdelay", "weatherdelay", "nasdelay",
                     "securitydelay", "lateaircraftdelay"]
        if c in df.columns
    ]
    if not cause_cols or "airline" not in df.columns:
        logger.warning("plot_delay_causes: required columns missing")
        return go.Figure()

    data = df[["airline"] + cause_cols].copy()
    data = data[data[cause_cols].sum(axis=1) > 0]
    if data.empty:
        return go.Figure()

    agg = data.groupby("airline")[cause_cols].mean().reset_index()
    agg["total"] = agg[cause_cols].sum(axis=1)
    agg = agg.sort_values("total", ascending=True)

    if "airline_name" in df.columns:
        name_map = df.drop_duplicates("airline").set_index("airline")["airline_name"].to_dict()
        agg["airline_label"] = agg["airline"].map(name_map).fillna(agg["airline"])
    else:
        agg["airline_label"] = agg["airline"]

    cause_names = [DELAY_CAUSE_LABELS.get(c, c) for c in cause_cols]
    cause_colors = ["#636efa", "#ef553b", "#00cc96", "#ab63fa", "#ffa15a"]

    fig = go.Figure()
    for i, col in enumerate(cause_cols):
        fig.add_trace(go.Bar(
            y=agg["airline_label"],
            x=agg[col],
            name=cause_names[i],
            orientation="h",
            marker_color=cause_colors[i % len(cause_colors)],
            hovertemplate=f"<b>%{{y}}</b><br>{cause_names[i]}: %{{x:.1f}} min<extra></extra>",
        ))

    fig.update_layout(
        barmode="stack",
        xaxis_title="Average Delay Contribution (minutes)",
        yaxis_title="",
    )
    _apply_plotly_theme(fig, "Delay Cause Breakdown by Airline")
    save_figure(fig, "delay_causes", "analysis")
    return fig


# ===========================================================================
# 8. Cancellation analysis
# ===========================================================================

def plot_cancellation_analysis(df: pd.DataFrame) -> go.Figure:
    """Dual chart: cancellation rate by airline + cancellation reasons.

    Business question: Which airlines cancel most and why?
    """
    data = _ensure_columns(df, ["airline", "is_cancelled"])
    if data.empty:
        return go.Figure()

    airline_cancel = (
        data.groupby("airline", as_index=False)
        .agg(cancel_rate=("is_cancelled", "mean"))
        .sort_values("cancel_rate", ascending=True)
    )
    airline_cancel["cancel_pct"] = (airline_cancel["cancel_rate"] * 100).round(1)

    if "airline_name" in df.columns:
        name_map = df.drop_duplicates("airline").set_index("airline")["airline_name"].to_dict()
        airline_cancel["airline_label"] = airline_cancel["airline"].map(name_map).fillna(airline_cancel["airline"])
    else:
        airline_cancel["airline_label"] = airline_cancel["airline"]

    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Cancellation Rate by Airline", "Cancellation Reasons"),
        column_widths=[0.6, 0.4],
    )

    fig.add_trace(go.Bar(
        y=airline_cancel["airline_label"],
        x=airline_cancel["cancel_pct"],
        orientation="h",
        marker_color="#ef553b",
        text=airline_cancel["cancel_pct"].apply(lambda v: f"{v:.1f}%"),
        textposition="outside",
        name="Cancel Rate",
        hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
    ), row=1, col=1)

    if "cancellation_reason" in df.columns:
        cancelled = df[df["is_cancelled"] == 1]
        if not cancelled.empty:
            reason_counts = (
                cancelled["cancellation_reason"]
                .value_counts()
                .reset_index()
            )
            reason_counts.columns = ["reason", "count"]
            fig.add_trace(go.Pie(
                labels=reason_counts["reason"],
                values=reason_counts["count"],
                hole=0.4,
                marker=dict(colors=CORPORATE_PALETTE[:len(reason_counts)]),
                textinfo="label+percent",
                name="Reasons",
            ), row=1, col=2)

    _apply_plotly_theme(fig, "Cancellation Analysis")
    fig.update_layout(showlegend=False)
    save_figure(fig, "cancellation_analysis", "analysis")
    return fig


# ===========================================================================
# 9. Correlation heatmap
# ===========================================================================

def plot_correlation_heatmap(
    df: pd.DataFrame,
) -> Tuple[go.Figure, plt.Figure]:
    """Correlation heatmap of numeric delay features.

    Business question: How do different delay metrics correlate?
    """
    numeric_cols = [
        c for c in [
            "arr_delay", "dep_delay", "carrierdelay", "weatherdelay",
            "nasdelay", "securitydelay", "lateaircraftdelay",
            "distance", "sched_elapsed", "actual_elapsed", "air_time",
        ]
        if c in df.columns
    ]

    if len(numeric_cols) < 2:
        logger.warning("plot_correlation_heatmap: not enough numeric columns")
        return go.Figure(), plt.subplots()[0]

    corr = df[numeric_cols].corr()

    label_map = {
        "arr_delay": "Arr Delay", "dep_delay": "Dep Delay",
        "carrierdelay": "Carrier", "weatherdelay": "Weather",
        "nasdelay": "NAS", "securitydelay": "Security",
        "lateaircraftdelay": "Late Aircraft",
        "distance": "Distance", "sched_elapsed": "Sched Elapsed",
        "actual_elapsed": "Actual Elapsed", "air_time": "Air Time",
    }
    labels = [label_map.get(c, c) for c in numeric_cols]

    # --- Plotly ---
    go_fig = go.Figure(go.Heatmap(
        z=corr.values,
        x=labels,
        y=labels,
        colorscale="RdBu_r",
        zmin=-1, zmax=1,
        text=np.round(corr.values, 2),
        texttemplate="%{text}",
        textfont=dict(size=10),
        hovertemplate=(
            "%{x} vs %{y}<br>r = %{z:.3f}<extra></extra>"
        ),
    ))
    _apply_plotly_theme(go_fig, "Feature Correlation Heatmap")
    save_figure(go_fig, "correlation_heatmap", "analysis")

    # --- Matplotlib ---
    mpl_fig, ax = plt.subplots(figsize=(10, 8))
    mpl_fig.set_facecolor("#1a1a2e")
    ax.set_facecolor("#1a1a2e")
    sns.heatmap(
        corr, annot=True, fmt=".2f", cmap="RdBu_r",
        vmin=-1, vmax=1, center=0,
        xticklabels=labels, yticklabels=labels,
        square=True, linewidths=0.5,
        cbar_kws={"shrink": 0.8},
        ax=ax,
        annot_kws={"fontsize": 9, "color": "white"},
    )
    ax.set_title("Feature Correlation Heatmap", color="white", fontsize=16)
    ax.tick_params(colors="white", labelsize=9)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    plt.setp(ax.get_yticklabels(), rotation=0)
    cbar = ax.collections[0].colorbar
    cbar.ax.tick_params(colors="white")

    save_figure(mpl_fig, "correlation_heatmap", "analysis")
    plt.close(mpl_fig)

    return go_fig, mpl_fig


# ===========================================================================
# 10. Delay map
# ===========================================================================

def plot_delay_map(
    df: pd.DataFrame,
    airport_lookup: Optional[pd.DataFrame] = None,
    sample: int = 5000,
) -> go.Figure:
    """Scatter geo plot of origin airports sized by delay rate.

    Business question: Where are delay hotspots geographically?
    """
    data = _ensure_columns(df, ["origin", "is_delayed"])
    if data.empty:
        return go.Figure()

    stats = (
        data.groupby("origin", as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
        )
        .query("total_flights >= 50")
    )
    stats["delay_pct"] = (stats["delay_rate"] * 100).round(1)

    # Attempt to get coordinates from the lookup table
    lat_col, lng_col = None, None
    iata_col = None

    if airport_lookup is not None and not airport_lookup.empty:
        for candidate in ["iata_code", "ident", "local_code"]:
            if candidate in airport_lookup.columns:
                iata_col = candidate
                break
        for candidate in ["latitude_deg", "lat"]:
            if candidate in airport_lookup.columns:
                lat_col = candidate
                break
        for candidate in ["longitude_deg", "lon", "lng"]:
            if candidate in airport_lookup.columns:
                lng_col = candidate
                break

    if iata_col and lat_col and lng_col:
        coords = airport_lookup[[iata_col, lat_col, lng_col]].copy()
        coords.columns = ["origin", "lat", "lng"]
        coords = coords.dropna(subset=["lat", "lng"])
        stats = stats.merge(coords, on="origin", how="inner")
    else:
        # Fallback: use a built-in mapping of major US airport coordinates
        MAJOR_AIRPORTS: Dict[str, Tuple[float, float]] = {
            "ATL": (33.64, -84.43), "DFW": (32.90, -97.04),
            "DEN": (39.86, -104.67), "ORD": (41.97, -87.91),
            "LAX": (33.94, -118.41), "JFK": (40.64, -73.78),
            "SFO": (37.62, -122.38), "SEA": (47.45, -122.31),
            "LAS": (36.08, -115.15), "MCO": (28.43, -81.31),
            "MIA": (25.79, -80.29), "CLT": (35.21, -80.94),
            "PHX": (33.44, -112.01), "IAH": (29.99, -95.34),
            "MSP": (44.88, -93.22), "DTW": (42.21, -83.35),
            "BOS": (42.37, -71.02), "PHL": (39.87, -75.24),
            "LGA": (40.78, -73.87), "FLL": (26.07, -80.15),
            "EWR": (40.69, -74.17), "SNA": (33.68, -117.87),
            "SAN": (32.73, -117.19), "DCA": (38.85, -77.04),
            "IAD": (38.95, -77.45), "BWI": (39.18, -76.67),
            "TPA": (27.98, -82.53), "PDX": (45.59, -122.60),
            "SLC": (40.79, -111.98), "STL": (38.75, -90.37),
            "BNA": (36.13, -86.67), "AUS": (30.19, -97.67),
            "RDU": (35.88, -78.79), "MCI": (39.30, -94.71),
            "SMF": (38.70, -121.59), "HNL": (21.32, -157.92),
        }
        stats["lat"] = stats["origin"].map(lambda x: MAJOR_AIRPORTS.get(x, (None, None))).str[0]
        stats["lng"] = stats["origin"].map(lambda x: MAJOR_AIRPORTS.get(x, (None, None))[1])
        stats = stats.dropna(subset=["lat", "lng"])

    if stats.empty:
        logger.warning("plot_delay_map: no geocoded airports found")
        return go.Figure()

    fig = go.Figure(go.Scattergeo(
        lon=stats["lng"],
        lat=stats["lat"],
        text=stats.apply(
            lambda r: f"{r['origin']}<br>Delay: {r['delay_pct']:.1f}%<br>Flights: {int(r['total_flights']):,}",
            axis=1,
        ),
        hoverinfo="text",
        marker=dict(
            size=stats["total_flights"].clip(10, sample).pow(0.5).values,
            color=stats["delay_pct"],
            colorscale="RdYlGn_r",
            colorbar=dict(title="Delay %"),
            opacity=0.8,
            line=dict(width=0.5, color="white"),
        ),
    ))

    fig.update_geos(
        scope="usa",
        showland=True, landcolor="#1e2a3a",
        showlakes=True, lakecolor="#16213e",
        showsubunits=True, subunitcolor="gray",
        projection_type="albers usa",
    )
    _apply_plotly_theme(fig, "Geographic Distribution of Airport Delay Rates")
    save_figure(fig, "delay_map", "analysis")
    return fig


# ===========================================================================
# 11. Pareto chart
# ===========================================================================

def plot_pareto(df: pd.DataFrame) -> go.Figure:
    """Pareto chart of delay causes (bar + cumulative % line).

    Business question: Which 20% of causes drive 80% of delays?
    """
    cause_cols = [
        c for c in ["carrierdelay", "weatherdelay", "nasdelay",
                     "securitydelay", "lateaircraftdelay"]
        if c in df.columns
    ]
    if not cause_cols:
        return go.Figure()

    data = df[cause_cols].copy()
    data = data[data.sum(axis=1) > 0]
    if data.empty:
        return go.Figure()

    totals = data.sum().sort_values(ascending=False)
    labels = [DELAY_CAUSE_LABELS.get(c, c) for c in totals.index]
    values = totals.values
    total = values.sum()

    cum_pct = np.cumsum(values) / total * 100

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(go.Bar(
        x=labels, y=values,
        name="Total Delay (min)",
        marker_color="#636efa",
        text=[f"{v:,.0f}" for v in values],
        textposition="outside",
        hovertemplate="%{x}: %{y:,.0f} min<extra></extra>",
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=labels, y=cum_pct,
        name="Cumulative %",
        mode="lines+markers",
        line=dict(color="#ef553b", width=3),
        marker=dict(size=10),
        hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
    ), secondary_y=True)

    fig.add_hline(
        y=80, line_dash="dash", line_color="#2ecc71",
        secondary_y=True,
        annotation_text="80% threshold",
        annotation_position="top right",
        annotation_font=dict(color="#2ecc71"),
    )

    fig.update_yaxes(title_text="Total Delay (minutes)", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative %", secondary_y=True, range=[0, 105])
    _apply_plotly_theme(fig, "Pareto Analysis: Delay Causes")
    save_figure(fig, "pareto", "analysis")
    return fig


# ===========================================================================
# 12. Route heatmap
# ===========================================================================

def plot_route_heatmap(
    df: pd.DataFrame, top_n: int = 20,
) -> go.Figure:
    """Horizontal bar of most delayed routes.

    Business question: Which flight routes are most problematic?
    """
    data = _ensure_columns(df, ["origin", "dest", "is_delayed"])
    if data.empty:
        return go.Figure()

    route_stats = (
        data.groupby(["origin", "dest"], as_index=False)
        .agg(
            delay_rate=("is_delayed", "mean"),
            total_flights=("is_delayed", "count"),
            avg_delay=("arr_delay", "mean") if "arr_delay" in data.columns else ("is_delayed", "mean"),
        )
        .query("total_flights >= 30")
        .sort_values("delay_rate", ascending=False)
        .head(top_n)
    )
    route_stats["delay_pct"] = (route_stats["delay_rate"] * 100).round(1)
    route_stats["route"] = route_stats["origin"] + " → " + route_stats["dest"]
    route_stats = route_stats.sort_values("delay_pct", ascending=True)

    fig = go.Figure(go.Bar(
        x=route_stats["delay_pct"],
        y=route_stats["route"],
        orientation="h",
        marker=dict(
            color=route_stats["delay_pct"],
            colorscale="RdYlGn_r",
            showscale=True,
            colorbar=dict(title="Delay %"),
        ),
        text=route_stats.apply(
            lambda r: f'{r["delay_pct"]:.1f}%  (n={int(r["total_flights"]):,})',
            axis=1,
        ),
        textposition="outside",
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Delay rate: %{x:.1f}%<br>"
            "Flights: %{customdata:,}<extra></extra>"
        ),
        customdata=route_stats["total_flights"],
    ))

    fig.update_layout(
        xaxis_title="Delay Rate (%)",
        yaxis_title="Route",
    )
    _apply_plotly_theme(fig, f"Top {top_n} Most Delayed Routes")
    save_figure(fig, "route_heatmap", "analysis")
    return fig


# ===========================================================================
# 13. ML results comparison
# ===========================================================================

def plot_ml_results(results_dict: Dict[str, Dict[str, float]]) -> go.Figure:
    """Side-by-side bar chart comparing model metrics.

    Business question: Which ML model performs best for delay prediction?
    """
    if not results_dict:
        return go.Figure()

    metric_names = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    models = list(results_dict.keys())

    fig = go.Figure()
    colors = px.colors.qualitative.D3

    for i, metric in enumerate(metric_names):
        values = [results_dict[m].get(metric, 0) for m in models]
        fig.add_trace(go.Bar(
            name=metric.replace("_", " ").title(),
            x=models,
            y=values,
            marker_color=colors[i % len(colors)],
            text=[f"{v:.3f}" for v in values],
            textposition="outside",
            hovertemplate=f"<b>%{{x}}</b><br>{metric}: %{{y:.4f}}<extra></extra>",
        ))

    fig.update_layout(
        barmode="group",
        xaxis_title="Model",
        yaxis_title="Score",
        yaxis=dict(range=[0, 1.1]),
    )
    _apply_plotly_theme(fig, "ML Model Performance Comparison")
    save_figure(fig, "ml_results", "ml")
    return fig


# ===========================================================================
# 14. Confusion matrices
# ===========================================================================

def plot_confusion_matrices(
    results_dict: Dict[str, Any],
) -> Tuple[go.Figure, plt.Figure]:
    """Confusion matrix heatmaps for all models.

    Business question: How do prediction errors differ across models?
    """
    models_with_cm = {
        k: v for k, v in results_dict.items()
        if isinstance(v, dict) and "confusion_matrix" in v
    }

    if not models_with_cm:
        logger.warning("plot_confusion_matrices: no confusion matrices found")
        empty_fig = go.Figure()
        empty_mpl, _ = plt.subplots()
        return empty_fig, empty_mpl

    n_models = len(models_with_cm)
    cols = min(n_models, 3)
    rows = (n_models + cols - 1) // cols

    # --- Plotly ---
    go_fig = make_subplots(
        rows=rows, cols=cols,
        subplot_titles=list(models_with_cm.keys()),
        horizontal_spacing=0.08,
        vertical_spacing=0.12,
    )

    for idx, (model_name, result) in enumerate(models_with_cm.items()):
        r = idx // cols + 1
        c = idx % cols + 1
        cm = np.array(result["confusion_matrix"])
        labels = ["Predicted 0", "Predicted 1"]
        y_labels = ["Actual 0", "Actual 1"]

        go_fig.add_trace(go.Heatmap(
            z=cm, x=labels, y=y_labels,
            colorscale="Blues",
            text=cm.astype(str),
            texttemplate="%{text}",
            textfont=dict(size=14, color="white"),
            showscale=False,
            hovertemplate="Actual: %{y}<br>Predicted: %{x}<br>Count: %{z}<extra></extra>",
        ), row=r, col=c)

    _apply_plotly_theme(go_fig, "Confusion Matrices")
    save_figure(go_fig, "confusion_matrices", "ml")

    # --- Matplotlib ---
    mpl_fig, axes = plt.subplots(rows, cols, figsize=(6 * cols, 5 * rows))
    mpl_fig.set_facecolor("#1a1a2e")
    if n_models == 1:
        axes = np.array([axes])
    axes = axes.flatten()

    for idx, (model_name, result) in enumerate(models_with_cm.items()):
        ax = axes[idx]
        ax.set_facecolor("#1a1a2e")
        cm = np.array(result["confusion_matrix"])
        sns.heatmap(
            cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=["Pred 0", "Pred 1"],
            yticklabels=["Actual 0", "Actual 1"],
            ax=ax, linewidths=0.5,
            annot_kws={"fontsize": 14, "color": "white"},
        )
        ax.set_title(model_name, color="white", fontsize=13)
        ax.tick_params(colors="white")
        plt.setp(ax.get_xticklabels(), color="white")
        plt.setp(ax.get_yticklabels(), color="white")

    for i in range(n_models, len(axes)):
        axes[i].set_visible(False)

    mpl_fig.suptitle("Confusion Matrices", color="white", fontsize=18, y=1.02)
    mpl_fig.tight_layout()

    save_figure(mpl_fig, "confusion_matrices", "ml")
    plt.close(mpl_fig)

    return go_fig, mpl_fig


# ===========================================================================
# 15. Feature importance
# ===========================================================================

def plot_feature_importance(
    importance_list: List[Dict[str, Any]],
    model_name: str = "Model",
) -> go.Figure:
    """Horizontal bar of top 15 features.

    Business question: What factors most influence flight delays?
    """
    if not importance_list:
        return go.Figure()

    df_imp = pd.DataFrame(importance_list)
    for name_col in ["feature", "name", "Feature", "Name"]:
        if name_col in df_imp.columns:
            df_imp = df_imp.rename(columns={name_col: "feature"})
            break
    for val_col in ["importance", "value", "Importance", "Value", "gain"]:
        if val_col in df_imp.columns:
            df_imp = df_imp.rename(columns={val_col: "importance"})
            break

    if "feature" not in df_imp.columns or "importance" not in df_imp.columns:
        logger.warning("plot_feature_importance: cannot identify feature/importance columns")
        return go.Figure()

    df_imp = df_imp.sort_values("importance", ascending=True).tail(15)
    df_imp["importance_norm"] = (
        df_imp["importance"] / df_imp["importance"].max()
    )

    fig = go.Figure(go.Bar(
        y=df_imp["feature"],
        x=df_imp["importance"],
        orientation="h",
        marker=dict(
            color=df_imp["importance_norm"],
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title="Relative"),
        ),
        text=df_imp["importance"].apply(lambda v: f"{v:.4f}"),
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Importance: %{x:.4f}<extra></extra>",
    ))

    fig.update_layout(
        xaxis_title="Feature Importance",
        yaxis_title="",
    )
    _apply_plotly_theme(fig, f"Top 15 Feature Importances — {model_name}")
    save_figure(fig, f"feature_importance_{model_name.lower().replace(' ', '_')}", "ml")
    return fig


# ===========================================================================
# 16. Airport clusters
# ===========================================================================

def plot_airport_clusters(cluster_df: pd.DataFrame) -> go.Figure:
    """Scatter plot of airport clusters (2D PCA-reduced).

    Business question: What distinct airport delay patterns exist?
    """
    required = ["origin"]
    pca_cols = [c for c in cluster_df.columns if c.startswith("pc_")]
    cluster_col = "cluster" if "cluster" in cluster_df.columns else None

    if not pca_cols or len(pca_cols) < 2:
        logger.warning("plot_airport_clusters: need at least 2 PCA columns (pc_*)")
        return go.Figure()

    x_col, y_col = pca_cols[0], pca_cols[1]
    data = cluster_df.dropna(subset=[x_col, y_col])

    if cluster_col:
        fig = px.scatter(
            data, x=x_col, y=y_col,
            color=cluster_col,
            hover_data=["origin"] if "origin" in data.columns else None,
            title="Airport Delay Clusters (PCA Projection)",
            color_discrete_sequence=px.colors.qualitative.Set2,
            template=PLOTLY_TEMPLATE,
        )
    else:
        fig = px.scatter(
            data, x=x_col, y=y_col,
            hover_data=["origin"] if "origin" in data.columns else None,
            title="Airport Delay Clusters (PCA Projection)",
            template=PLOTLY_TEMPLATE,
        )

    fig.update_traces(marker=dict(size=8, opacity=0.8))
    _apply_plotly_theme(fig, "Airport Delay Clusters (PCA Projection)")
    save_figure(fig, "airport_clusters", "analysis")
    return fig


# ===========================================================================
# 17. Time series decomposition
# ===========================================================================

def plot_time_series_decomposition(
    ts_df: pd.DataFrame,
) -> Tuple[go.Figure, plt.Figure]:
    """Multi-panel time series showing trend and seasonality.

    Business question: What are the underlying trends in delay rates over time?
    """
    required = ["date", "value"]
    present = [c for c in required if c in ts_df.columns]
    if len(present) < 2:
        # Try alternate column names
        for alt_map in [
            {"flight_date": "date", "delay_rate": "value"},
            {"date": "date", "delay_rate": "value"},
            {"month": "date", "is_delayed": "value"},
        ]:
            if all(k in ts_df.columns for k in alt_map):
                ts_df = ts_df.rename(columns=alt_map)
                break

    if "date" not in ts_df.columns or "value" not in ts_df.columns:
        logger.warning("plot_time_series_decomposition: need 'date' and 'value' columns")
        empty_fig = go.Figure()
        empty_mpl, _ = plt.subplots()
        return empty_fig, empty_mpl

    ts_df = ts_df.sort_values("date").copy()
    ts_df["date"] = pd.to_datetime(ts_df["date"], errors="coerce")
    ts_df = ts_df.dropna(subset=["date", "value"])

    # Compute rolling trend
    ts_df["trend"] = ts_df["value"].rolling(window=7, min_periods=1, center=True).mean()
    ts_df["residual"] = ts_df["value"] - ts_df["trend"]

    # --- Plotly ---
    go_fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        subplot_titles=("Observed", "Trend (7-day MA)", "Residuals"),
        vertical_spacing=0.08,
    )

    go_fig.add_trace(go.Scatter(
        x=ts_df["date"], y=ts_df["value"],
        mode="lines", name="Observed",
        line=dict(color="#636efa", width=1.5),
        hovertemplate="%{x|%Y-%m-%d}<br>Value: %{y:.3f}<extra></extra>",
    ), row=1, col=1)

    go_fig.add_trace(go.Scatter(
        x=ts_df["date"], y=ts_df["trend"],
        mode="lines", name="Trend",
        line=dict(color="#ef553b", width=2.5),
        hovertemplate="Trend: %{y:.3f}<extra></extra>",
    ), row=2, col=1)

    go_fig.add_trace(go.Scatter(
        x=ts_df["date"], y=ts_df["residual"],
        mode="lines", name="Residual",
        line=dict(color="#00cc96", width=1),
        hovertemplate="Residual: %{y:.3f}<extra></extra>",
    ), row=3, col=1)
    go_fig.add_hline(y=0, line_dash="dash", line_color="gray", row=3, col=1)

    _apply_plotly_theme(go_fig, "Time Series Decomposition of Delay Rate")
    save_figure(go_fig, "time_series_decomposition", "analysis")

    # --- Matplotlib ---
    mpl_fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    mpl_fig.set_facecolor("#1a1a2e")
    mpl_fig.suptitle("Time Series Decomposition", color="white", fontsize=16)

    panels = [
        (axes[0], ts_df["value"], "Observed", "#636efa"),
        (axes[1], ts_df["trend"], "Trend (7-day MA)", "#ef553b"),
        (axes[2], ts_df["residual"], "Residuals", "#00cc96"),
    ]
    for ax, series, title, color in panels:
        ax.set_facecolor("#1a1a2e")
        ax.plot(ts_df["date"], series, color=color, linewidth=1.5)
        ax.set_title(title, color="white", fontsize=12)
        ax.tick_params(colors="white", labelsize=9)
        for spine in ax.spines.values():
            spine.set_edgecolor("gray")

    axes[2].axhline(0, ls="--", color="gray", lw=0.8)
    axes[2].set_xlabel("Date", color="white")
    mpl_fig.tight_layout()

    save_figure(mpl_fig, "time_series_decomposition", "analysis")
    plt.close(mpl_fig)

    return go_fig, mpl_fig


# ===========================================================================
# 18. KPI dashboard
# ===========================================================================

def plot_kpi_dashboard(kpi_dict: Dict[str, Any]) -> go.Figure:
    """KPI dashboard with gauge-style charts and big-number cards.

    Business question: What are the headline operational metrics?

    Expected keys in *kpi_dict*:
        - delay_rate: float (0–1)
        - avg_delay: float (minutes)
        - cancellation_rate: float (0–1)
        - on_time_pct: float (0–1)
        - revenue_loss: float (USD)
    """
    metrics = [
        ("Delay Rate", kpi_dict.get("delay_rate", 0), "%", 100,
         "#e74c3c", 0, 100, [0, 30, 60, 100]),
        ("Avg Delay", kpi_dict.get("avg_delay", 0), " min", 1,
         "#f39c12", 0, 120, [0, 30, 60, 90, 120]),
        ("Cancellation Rate", kpi_dict.get("cancellation_rate", 0), "%", 100,
         "#e74c3c", 0, 30, [0, 5, 10, 20, 30]),
        ("On-Time %", kpi_dict.get("on_time_pct", 0), "%", 100,
         "#2ecc71", 0, 100, [0, 50, 75, 90, 100]),
        ("Revenue Loss", kpi_dict.get("revenue_loss", 0) / 1e6, "M", 1,
         "#9b59b6", 0, None, None),
    ]

    n = len(metrics)
    fig = make_subplots(
        rows=1, cols=n,
        specs=[[{"type": "indicator"}] * n],
        subplot_titles=[m[0] for m in metrics],
    )

    for i, (name, raw_val, suffix, multiplier, color, base, domain_max, steps) in enumerate(metrics):
        display_val = raw_val * multiplier
        suffix_display = suffix
        if name == "Revenue Loss":
            suffix_display = "M USD"
            display_val = raw_val  # already in millions from the metric

        gauge_steps = None
        if steps and domain_max:
            gauge_steps = []
            for j in range(len(steps) - 1):
                gauge_steps.append(dict(
                    range=[steps[j], steps[j + 1]],
                    color="rgba(0,0,0,0.1)",
                ))

        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=round(display_val, 2),
            number=dict(
                suffix=suffix_display,
                font=dict(size=26, color="white"),
            ),
            gauge=dict(
                axis=dict(range=[0, domain_max] if domain_max else None, tickcolor="white"),
                bar=dict(color=color),
                bgcolor="#1a1a2e",
                borderwidth=0,
                steps=gauge_steps,
            ),
        ), row=1, col=i + 1)

    _apply_plotly_theme(fig, "Operational KPI Dashboard")
    fig.update_layout(height=400)
    save_figure(fig, "kpi_dashboard", "dashboard")
    return fig
