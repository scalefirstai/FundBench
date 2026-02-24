#!/usr/bin/env python3
"""Download XBRL financial data from SEC EDGAR, normalize and output Parquet."""

from __future__ import annotations

import argparse
import logging
import os
import time
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://www.sec.gov/files/dera/data/financial-statement-data-sets"
USER_AGENT = os.environ.get("SEC_USER_AGENT", "FundBench Research benchmark@fundbench.org")
OUTPUT_DIR = Path("data/xbrl")


def download_quarter(year: int, quarter: int, force: bool = False) -> Path:
    filename = f"{year}q{quarter}.zip"
    url = f"{BASE_URL}/{filename}"
    out_dir = OUTPUT_DIR / f"year={year}" / f"quarter={quarter}"
    zip_path = out_dir / filename

    if zip_path.exists() and not force:
        logger.info("Already downloaded: %s", zip_path)
        return zip_path

    out_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Downloading %s", url)
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=300)
    resp.raise_for_status()

    with open(zip_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1 << 20):
            f.write(chunk)

    logger.info("Downloaded %s", zip_path)
    return zip_path


def extract_and_convert(zip_path: Path, year: int, quarter: int) -> None:
    import duckdb
    import zipfile

    conn = duckdb.connect(":memory:")
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".tsv") and not name.endswith(".txt"):
                continue

            logger.info("Extracting %s", name)
            with zf.open(name) as f:
                data = f.read()

            tmp_path = zip_path.parent / Path(name).name
            tmp_path.write_bytes(data)

            parquet_dir = OUTPUT_DIR / f"year={year}" / f"quarter={quarter}"
            parquet_dir.mkdir(parents=True, exist_ok=True)
            stem = Path(name).stem.lower()
            parquet_path = parquet_dir / f"{stem}.parquet"

            try:
                conn.execute(f"""
                    COPY (SELECT * FROM read_csv_auto('{tmp_path}', delim='\t'))
                    TO '{parquet_path}' (FORMAT PARQUET)
                """)
                logger.info("Written %s", parquet_path)
            except Exception as e:
                logger.warning("Failed to convert %s: %s", name, e)
            finally:
                tmp_path.unlink()

    conn.close()
    time.sleep(0.1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest XBRL financial data from SEC EDGAR")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--quarter", type=int, choices=[1, 2, 3, 4], required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    zip_path = download_quarter(args.year, args.quarter, force=args.force)
    extract_and_convert(zip_path, args.year, args.quarter)


if __name__ == "__main__":
    main()
