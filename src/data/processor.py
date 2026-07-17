import logging
from typing import Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

CANCEL_CODE_MAP = {"A": "Carrier", "B": "Weather", "C": "NAS", "D": "Security"}


def clean_flight_data(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Cleaning flight data: %d rows", len(df))
    data = df.copy()

    data["FlightDate"] = pd.to_datetime(data["FlightDate"], errors="coerce")

    for col in ["CRSDepTime", "DepTime", "CRSArrTime", "ArrTime"]:
        if col in data.columns:
            data[col] = (
                data[col]
                .fillna(0)
                .astype(int)
                .astype(str)
                .str.zfill(4)
            )
            data[col] = data[col].apply(
                lambda x: f"{x[:2]}:{x[2:]}" if len(x) == 4 else None
            )

    for col in [
        "DepDelayMinutes", "DepDelay", "ArrDelayMinutes", "ArrDelay",
        "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
    ]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0)

    num_cols = [
        "CRSElapsedTime", "ActualElapsedTime", "AirTime",
        "Distance", "DistanceGroup", "Flights",
    ]
    for col in num_cols:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    int_cols = ["Year", "Quarter", "Month", "DayofMonth", "DayOfWeek"]
    for col in int_cols:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce").astype("Int64")

    bool_cols = ["Cancelled", "Diverted"]
    for col in bool_cols:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0).astype(int)

    if "CancellationCode" in data.columns:
        data["CancellationReason"] = (
            data["CancellationCode"]
            .map(CANCEL_CODE_MAP)
            .fillna("Unknown")
        )

    data.columns = [c.lower() for c in data.columns]
    data = data.rename(
        columns={
            "reporting_airline": "airline",
            "tail_number": "tail_num",
            "flight_number_reporting_airline": "flight_num",
            "origincityname": "origin_city",
            "originstatename": "origin_state",
            "destcityname": "dest_city",
            "deststatename": "dest_state",
            "crsdeptime": "sched_dep_time",
            "deptime": "actual_dep_time",
            "depdelayminutes": "dep_delay",
            "crsarrtime": "sched_arr_time",
            "arrtime": "actual_arr_time",
            "arrdelayminutes": "arr_delay",
            "crselapsedtime": "sched_elapsed",
            "actualelapsedtime": "actual_elapsed",
            "airtime": "air_time",
        }
    )

    logger.info("Cleaning complete: %d rows, %d columns", len(data), len(data.columns))
    return data


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Engineering features...")
    data = df.copy()

    data["is_delayed"] = (data["arr_delay"] > 15).astype(int)
    data["is_severe_delay"] = (data["arr_delay"] > 60).astype(int)
    data["delay_category"] = pd.cut(
        data["arr_delay"],
        bins=[-999, -1, 0, 15, 30, 60, 120, 999],
        labels=["Early", "OnTime", "Minor", "Moderate", "Significant", "Severe", "Critical"],
        right=True,
    )

    data["flight_date"] = pd.to_datetime(data["flightdate"], errors="coerce")

    data["year"] = data["flight_date"].dt.year
    data["month"] = data["flight_date"].dt.month
    data["day"] = data["flight_date"].dt.day
    data["dayofweek"] = data["flight_date"].dt.dayofweek
    data["quarter"] = data["flight_date"].dt.quarter
    data["weekend"] = (data["dayofweek"] >= 5).astype(int)
    data["season"] = data["month"].map(
        {12: "Winter", 1: "Winter", 2: "Winter",
         3: "Spring", 4: "Spring", 5: "Spring",
         6: "Summer", 7: "Summer", 8: "Summer",
         9: "Fall", 10: "Fall", 11: "Fall"}
    )

    if "sched_dep_time" in data.columns:
        data["dep_hour"] = (
            data["sched_dep_time"]
            .str.split(":")
            .str[0]
            .fillna("0")
            .astype(int)
        )
        data["time_of_day"] = pd.cut(
            data["dep_hour"],
            bins=[-1, 5, 11, 17, 21, 24],
            labels=["RedEye", "Morning", "Afternoon", "Evening", "LateNight"],
            right=True,
        )

    if "actual_elapsed" in data.columns and "sched_elapsed" in data.columns:
        data["elapsed_ratio"] = data["actual_elapsed"] / data["sched_elapsed"].replace(0, np.nan)

    if "distance" in data.columns:
        data["distance_km"] = data["distance"] * 1.60934
        data["is_long_haul"] = (data["distance"] >= 1500).astype(int)

    if "carrierdelay" in data.columns:
        delay_cols = ["carrierdelay", "weatherdelay", "nasdelay", "securitydelay", "lateaircraftdelay"]
        data["total_delay_breakdown"] = data[delay_cols].sum(axis=1)
        data["primary_delay_cause"] = data[delay_cols].idxmax(axis=1)
        data["primary_delay_cause"] = (
            data["primary_delay_cause"]
            .replace(
                {
                    "carrierdelay": "Carrier",
                    "weatherdelay": "Weather",
                    "nasdelay": "NAS",
                    "securitydelay": "Security",
                    "lateaircraftdelay": "Late Aircraft",
                }
            )
        )
        data["no_delay_breakdown"] = (data["total_delay_breakdown"] == 0).astype(int)

    if "cancelled" in data.columns:
        data["is_cancelled"] = data["cancelled"].astype(int)

    if "diverted" in data.columns:
        data["is_diverted"] = data["diverted"].astype(int)

    airline_mapping = {
        "AA": "American Airlines", "AS": "Alaska Airlines",
        "B6": "JetBlue Airways", "DL": "Delta Air Lines",
        "F9": "Frontier Airlines", "G4": "Allegiant Air",
        "HA": "Hawaiian Airlines", "MQ": "Envoy Air",
        "NK": "Spirit Airlines", "OH": "PSA Airlines",
        "OO": "SkyWest Airlines", "UA": "United Airlines",
        "WN": "Southwest Airlines", "YX": "Republic Airways",
        "9E": "Endeavor Air", "EV": "ExpressJet",
    }
    if "airline" in data.columns:
        data["airline_name"] = data["airline"].map(airline_mapping).fillna(data["airline"])

    logger.info("Feature engineering complete: %d features", len(data.columns))
    return data


def remove_outliers(
    df: pd.DataFrame,
    column: str = "arr_delay",
    lower_quantile: float = 0.005,
    upper_quantile: float = 0.995,
) -> pd.DataFrame:
    lo = df[column].quantile(lower_quantile)
    hi = df[column].quantile(upper_quantile)
    out = df[(df[column] >= lo) & (df[column] <= hi)].copy()
    removed = len(df) - len(out)
    logger.info("Removed %d outliers from %s [%.1f, %.1f]", removed, column, lo, hi)
    return out


def handle_missing_values(df: pd.DataFrame, threshold: float = 0.5) -> pd.DataFrame:
    before = df.shape[1]
    null_pct = df.isnull().mean()
    cols_to_drop = null_pct[null_pct > threshold].index.tolist()
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)
        logger.info("Dropped %d columns with >%.0f%% missing: %s",
                     len(cols_to_drop), threshold * 100, cols_to_drop)
    return df
