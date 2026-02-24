#!/usr/bin/env python3
"""Download reference data: Treasury yield curves, Fed H.15 rates, OpenFIGI, Fama-French."""

from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import os
import time
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path("data/reference")
USER_AGENT = os.environ.get("SEC_USER_AGENT", "FundBench Research benchmark@fundbench.org")


def ingest_treasury(start_year: int = 2022, end_year: int = 2024) -> None:
    """Download daily Treasury par yield curves from Treasury Fiscal Data API."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    url = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates"

    all_rows = []
    for year in range(start_year, end_year + 1):
        params = {
            "filter": f"record_date:gte:{year}-01-01,record_date:lte:{year}-12-31",
            "page[size]": 10000,
        }
        logger.info("Fetching Treasury data for %d", year)
        resp = requests.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        all_rows.extend(data.get("data", []))
        time.sleep(0.5)

    if all_rows:
        import duckdb
        conn = duckdb.connect(":memory:")
        conn.execute("CREATE TABLE raw AS SELECT * FROM ?", [all_rows])
        parquet_path = OUTPUT_DIR / "yield_curves.parquet"
        conn.execute(f"COPY raw TO '{parquet_path}' (FORMAT PARQUET)")
        conn.close()
        logger.info("Written %s (%d rows)", parquet_path, len(all_rows))


def ingest_h15() -> None:
    """Download Fed H.15 selected interest rates CSV."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    url = "https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15&series=bf17364827e38702b42a58cf8eaa3f78&lastobs=&from=01/01/2022&to=12/31/2024&filetype=csv&label=include&layout=seriescolumn"

    logger.info("Fetching Fed H.15 data")
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    resp.raise_for_status()

    parquet_path = OUTPUT_DIR / "fx_rates.parquet"
    import duckdb
    conn = duckdb.connect(":memory:")
    tmp_path = OUTPUT_DIR / "h15_raw.csv"
    tmp_path.write_text(resp.text)
    try:
        conn.execute(f"""
            COPY (SELECT * FROM read_csv_auto('{tmp_path}', skip=5))
            TO '{parquet_path}' (FORMAT PARQUET)
        """)
        logger.info("Written %s", parquet_path)
    except Exception as e:
        logger.warning("H.15 conversion issue: %s", e)
    finally:
        tmp_path.unlink(missing_ok=True)
    conn.close()


def ingest_openfigi(cusips_file: str | None = None) -> None:
    """Batch CUSIP lookup via OpenFIGI API (25 req/min rate limit)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    api_key = os.environ.get("OPENFIGI_API_KEY", "")

    if cusips_file and Path(cusips_file).exists():
        with open(cusips_file) as f:
            cusips = [line.strip() for line in f if line.strip()]
    else:
        # Default sample CUSIPs for testing
        cusips = ["037833100", "594918104", "67066G104", "02079K107", "023135106"]

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["X-OPENFIGI-APIKEY"] = api_key

    results = []
    batch_size = 10
    for i in range(0, len(cusips), batch_size):
        batch = cusips[i:i + batch_size]
        payload = [{"idType": "ID_CUSIP", "idValue": c} for c in batch]

        logger.info("OpenFIGI batch %d-%d", i, i + len(batch))
        resp = requests.post(
            "https://api.openfigi.com/v3/mapping",
            json=payload,
            headers=headers,
            timeout=30,
        )
        resp.raise_for_status()

        for j, item in enumerate(resp.json()):
            if "data" in item and item["data"]:
                d = item["data"][0]
                results.append({
                    "cusip": batch[j],
                    "figi": d.get("figi", ""),
                    "name": d.get("name", ""),
                    "ticker": d.get("ticker", ""),
                    "exchCode": d.get("exchCode", ""),
                    "securityType": d.get("securityType", ""),
                })

        # Rate limit: 25 req/min = ~2.4s between batches
        time.sleep(2.5)

    if results:
        import duckdb
        conn = duckdb.connect(":memory:")
        conn.execute("CREATE TABLE raw AS SELECT * FROM ?", [results])
        parquet_path = OUTPUT_DIR / "security_master.parquet"
        conn.execute(f"COPY raw TO '{parquet_path}' (FORMAT PARQUET)")
        conn.close()
        logger.info("Written %s (%d records)", parquet_path, len(results))


def ingest_fama_french() -> None:
    """Download Fama-French 3 factor data from Ken French's data library."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip"

    logger.info("Fetching Fama-French factors")
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    resp.raise_for_status()

    import zipfile
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        for name in zf.namelist():
            if name.endswith(".CSV") or name.endswith(".csv"):
                with zf.open(name) as f:
                    data = f.read()
                tmp_path = OUTPUT_DIR / "ff_raw.csv"
                tmp_path.write_bytes(data)

                import duckdb
                conn = duckdb.connect(":memory:")
                parquet_path = OUTPUT_DIR / "fama_french.parquet"
                try:
                    conn.execute(f"""
                        COPY (SELECT * FROM read_csv_auto('{tmp_path}', skip=3))
                        TO '{parquet_path}' (FORMAT PARQUET)
                    """)
                    logger.info("Written %s", parquet_path)
                except Exception as e:
                    logger.warning("FF conversion issue: %s", e)
                finally:
                    tmp_path.unlink(missing_ok=True)
                conn.close()
                break


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest reference data")
    parser.add_argument("--source", required=True, choices=["treasury", "h15", "openfigi", "fama-french"])
    parser.add_argument("--start-year", type=int, default=2022)
    parser.add_argument("--end-year", type=int, default=2024)
    parser.add_argument("--cusips-file", default=None, help="File with CUSIPs for OpenFIGI lookup")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.source == "treasury":
        ingest_treasury(args.start_year, args.end_year)
    elif args.source == "h15":
        ingest_h15()
    elif args.source == "openfigi":
        ingest_openfigi(args.cusips_file)
    elif args.source == "fama-french":
        ingest_fama_french()


if __name__ == "__main__":
    main()
