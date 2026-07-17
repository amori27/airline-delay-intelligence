#!/usr/bin/env python3
"""Run the complete Airline Delay Intelligence data pipeline."""
import argparse, sys, logging
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.config import settings
from src.utils.logging import setup_logging
from src.data.collector import download_bts_data, download_airport_lookup, save_dataframe
from src.data.processor import clean_flight_data, engineer_features, remove_outliers

def main():
    parser = argparse.ArgumentParser(description="Airline Delay Intelligence Pipeline")
    parser.add_argument("--start-year", type=int, default=2023)
    parser.add_argument("--end-year", type=int, default=2024)
    parser.add_argument("--sample", type=int, help="Sample rows after processing")
    parser.add_argument("--skip-download", action="store_true", help="Skip BTS download")
    args = parser.parse_args()

    logger = setup_logging("pipeline")
    logger.info("Starting Airline Delay Intelligence Pipeline")

    if not args.skip_download:
        logger.info("Step 1: Downloading BTS data...")
        df = download_bts_data(args.start_year, args.end_year)
        save_dataframe(df, "flights_raw")

        logger.info("Step 2: Downloading airport lookup...")
        airports = download_airport_lookup()
        save_dataframe(airports, "airports", subdir="external")
    else:
        from src.data.collector import load_dataframe
        df = load_dataframe("flights_raw")

    logger.info("Step 3: Cleaning data...")
    df = clean_flight_data(df)
    save_dataframe(df, "flights_clean", subdir="interim")

    logger.info("Step 4: Engineering features...")
    df = engineer_features(df)
    df = remove_outliers(df)

    if args.sample and len(df) > args.sample:
        df = df.sample(n=args.sample, random_state=42)
        logger.info("Sampled to %d rows", len(df))

    save_dataframe(df, "flights_processed", subdir="processed")
    logger.info("Pipeline complete. Processed %d rows, %d columns", len(df), len(df.columns))

if __name__ == "__main__":
    main()
