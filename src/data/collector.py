import json
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from tqdm.auto import tqdm

from src.utils.config import settings
from src.utils.logging import setup_logging

logger = setup_logging(__name__)

BTS_DOWNLOAD_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_{year}_{month}.zip"
)

BTS_COLUMNS = [
    "Year", "Quarter", "Month", "DayofMonth", "DayOfWeek", "FlightDate",
    "Reporting_Airline", "Tail_Number", "Flight_Number_Reporting_Airline",
    "OriginAirportID", "Origin", "OriginCityName", "OriginStateName",
    "DestAirportID", "Dest", "DestCityName", "DestStateName",
    "CRSDepTime", "DepTime", "DepDelayMinutes", "DepDelay",
    "CRSArrTime", "ArrTime", "ArrDelayMinutes", "ArrDelay",
    "Cancelled", "CancellationCode", "Diverted",
    "CRSElapsedTime", "ActualElapsedTime", "AirTime", "Flights",
    "Distance", "DistanceGroup",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
]

CANCEL_CODES = {"A": "Carrier", "B": "Weather", "C": "NAS", "D": "Security"}


def _download_month(year: int, month: int, timeout: int = 300) -> Optional[pd.DataFrame]:
    url = BTS_DOWNLOAD_URL.format(year=year, month=month)
    logger.info("Downloading %s ...", url)

    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Failed to download %s: %s", url, exc)
        return None

    try:
        with zipfile.ZipFile(BytesIO(resp.content)) as zf:
            csv_name = next(n for n in zf.namelist() if n.endswith(".csv"))
            df = pd.read_csv(
                zf.open(csv_name),
                encoding="latin-1",
                low_memory=False,
                usecols=lambda c: c in BTS_COLUMNS,
            )
    except Exception as exc:
        logger.warning("Failed to parse %s: %s", url, exc)
        return None

    df["_source_year"] = year
    df["_source_month"] = month
    logger.info("Loaded %d rows from %s", len(df), url)
    return df


def download_bts_data(
    start_year: int | None = None,
    end_year: int | None = None,
    max_workers: int = 4,
) -> pd.DataFrame:
    start_year = start_year or settings.DATA_START_YEAR
    end_year = end_year or settings.DATA_END_YEAR

    months = []
    for y in range(start_year, end_year + 1):
        for m in range(1, 13):
            months.append((y, m))

    results: list[pd.DataFrame] = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        fut_map = {pool.submit(_download_month, y, m): (y, m) for y, m in months}
        for fut in tqdm(
            as_completed(fut_map), total=len(months), desc="Downloading BTS data"
        ):
            df = fut.result()
            if df is not None and not df.empty:
                results.append(df)

    if not results:
        msg = "No BTS data could be downloaded. Check network / BTS availability."
        logger.error(msg)
        raise RuntimeError(msg)

    df = pd.concat(results, ignore_index=True)

    dedup_cols = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline",
                  "Origin", "Dest", "CRSDepTime", "CRSArrTime"]
    before = len(df)
    df = df.drop_duplicates(subset=dedup_cols)
    logger.info("Dropped %d duplicates across %d months", before - len(df), len(results))

    return df


def download_airport_lookup() -> pd.DataFrame:
    url = "https://raw.githubusercontent.com/datasets/airport-codes/main/data/airport-codes.csv"
    logger.info("Downloading airport codes from %s", url)
    try:
        df = pd.read_csv(url)
        us = df[df["iso_country"] == "US"].copy()
        logger.info("Loaded %d US airports", len(us))
        return us
    except Exception as exc:
        logger.warning("Failed to download airport codes: %s", exc)
        return pd.DataFrame()


def download_airline_lookup() -> pd.DataFrame:
    url = (
        "https://raw.githubusercontent.com/"
        "microsoft/PowerBI-Desktop-Samples/"
        "main/Sample%20Reports/Airline%20Dataset/Airlines.csv"
    )
    logger.info("Downloading airline lookup from %s", url)
    try:
        df = pd.read_csv(url)
        logger.info("Loaded %d airlines", len(df))
        return df
    except Exception as exc:
        logger.warning("Failed to download airline lookup: %s", exc)
        return pd.DataFrame()


def save_dataframe(df: pd.DataFrame, name: str, subdir: str = "raw") -> Path:
    out_dir = settings.DATA_DIR / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.parquet"
    df.to_parquet(path, index=False)
    logger.info("Saved %s (%d rows, %d cols) to %s", name, len(df), len(df.columns), path)
    return path


def load_dataframe(name: str, subdir: str = "raw") -> pd.DataFrame:
    path = settings.DATA_DIR / subdir / f"{name}.parquet"
    return pd.read_parquet(path)
