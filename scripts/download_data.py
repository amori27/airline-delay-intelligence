#!/usr/bin/env python3
"""Download BTS flight data and airport lookup, then save as parquet."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.collector import (
    download_airline_lookup,
    download_airport_lookup,
    download_bts_data,
    save_dataframe,
)
from src.utils.config import settings
from src.utils.logging import setup_logging


def main():
    parser = argparse.ArgumentParser(description="Download airline data from BTS")
    parser.add_argument("--start-year", type=int, default=2023, help="First year to download")
    parser.add_argument("--end-year", type=int, default=2024, help="Last year to download")
    parser.add_argument("--skip-airports", action="store_true", help="Skip airport lookup download")
    parser.add_argument("--skip-airlines", action="store_true", help="Skip airline lookup download")
    args = parser.parse_args()

    logger = setup_logging("download")
    logger.info("Starting data download (%d–%d)", args.start_year, args.end_year)

    try:
        logger.info("Step 1: Downloading BTS flight data...")
        df = download_bts_data(args.start_year, args.end_year)
        path = save_dataframe(df, "flights_raw")
        logger.info("Saved flights_raw to %s", path)
    except (OSError, ValueError) as e:
        logger.error("Failed to download BTS data: %s", e)
        sys.exit(1)

    if not args.skip_airports:
        try:
            logger.info("Step 2: Downloading airport lookup...")
            airports = download_airport_lookup()
            path = save_dataframe(airports, "airports", subdir="external")
            logger.info("Saved airports to %s", path)
        except (OSError, ValueError) as e:
            logger.error("Failed to download airport lookup: %s", e)

    if not args.skip_airlines:
        try:
            logger.info("Step 3: Downloading airline lookup...")
            airlines = download_airline_lookup()
            path = save_dataframe(airlines, "airlines", subdir="external")
            logger.info("Saved airlines to %s", path)
        except (OSError, ValueError) as e:
            logger.error("Failed to download airline lookup: %s", e)

    print("\n=== Download Summary ===")
    print(f"BTS flights : {len(df):,} rows, {len(df.columns)} columns")
    print(f"Date range  : {args.start_year}–{args.end_year}")
    print(f"Output dir  : {settings.RAW_DIR}")
    print("Done.")


if __name__ == "__main__":
    main()
