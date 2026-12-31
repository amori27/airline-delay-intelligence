import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis.kpis import (
    calculate_avg_delay,
    calculate_cancellation_rate,
    calculate_delay_rate,
    calculate_on_time_performance,
)
from src.data.processor import handle_missing_values, remove_outliers


@pytest.fixture
def flights():
    return pd.DataFrame(
        {
            "airline": ["AA", "AA", "DL", "DL", "UA"],
            "origin": ["JFK", "JFK", "ATL", "ATL", "ORD"],
            "arr_delay": [0, 30, 10, 60, np.nan],
            "cancelled": [0, 0, 0, 0, 1],
            "diverted": [0, 0, 0, 0, 0],
        }
    )


def test_delay_rate_uses_15_minute_threshold(flights):
    result = calculate_delay_rate(flights)
    assert result["total_flights"] == 5
    assert result["delayed_count"] == 2
    assert result["delay_rate_pct"] == 40.0


def test_avg_delay_all_and_delayed_only(flights):
    result = calculate_avg_delay(flights)
    assert result["all_flights"]["count"] == 4
    assert result["all_flights"]["mean"] == 25.0
    assert result["delayed_only"]["mean"] == 45.0
    assert result["delayed_only"]["max"] == 60.0


def test_avg_delay_with_no_delays():
    df = pd.DataFrame({"arr_delay": [1, 2], "cancelled": [0, 0], "diverted": [0, 0]})
    assert calculate_avg_delay(df)["delayed_only"]["count"] == 0


def test_on_time_performance(flights):
    result = calculate_on_time_performance(flights)
    assert result["overall"]["on_time_count"] == 3
    assert result["overall"]["on_time_pct"] == 60.0
    strict = calculate_on_time_performance(flights, threshold=5)
    assert strict["overall"]["on_time_count"] == 2


def test_cancellation_rate(flights):
    result = calculate_cancellation_rate(flights)
    assert result["overall"]["cancelled_count"] == 1
    assert result["overall"]["cancellation_pct"] == 20.0
    ua = next(r for r in result["by_airline"] if r["airline"] == "UA")
    assert ua["cancellation_pct"] == 100.0


def test_empty_frame_does_not_divide_by_zero():
    empty = pd.DataFrame({"arr_delay": [], "cancelled": [], "diverted": []})
    assert calculate_delay_rate(empty)["delay_rate_pct"] == 0.0


def test_remove_outliers_drops_extremes():
    df = pd.DataFrame({"arr_delay": list(range(100)) + [10_000]})
    out = remove_outliers(df, lower_quantile=0.0, upper_quantile=0.99)
    assert out["arr_delay"].max() < 10_000
    assert len(out) == 100


def test_handle_missing_values_drops_sparse_columns():
    df = pd.DataFrame({"a": [1, 2, 3, 4], "b": [None, None, None, 1]})
    out = handle_missing_values(df, threshold=0.5)
    assert list(out.columns) == ["a"]
