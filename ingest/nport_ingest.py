#!/usr/bin/env python3
"""Download N-PORT quarterly data from SEC EDGAR, convert to partitioned Parquet."""

from __future__ import annotations

import argparse
import io
import logging
import os
import time
import zipfile
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://www.sec.gov/files/dera/data/form-nport-data"
USER_AGENT = os.environ.get(
    "SEC_USER_AGENT",
    "FundBench Research benchmark@fundbench.org",
)
OUTPUT_DIR = Path("data/nport")

# N-PORT tables extracted from the ZIP
NPORT_TABLES = [
    "FUND_REPORTED_INFO",
    "INVESTMENT_OR_SECURITY",
    "INTEREST_RATE_RISK",
    "BORROWER",
    "EXPLANATORY_NOTE",
]


def download_quarter(year: int, quarter: int, force: bool = False) -> Path:
    """Download N-PORT ZIP for a given year/quarter."""
    filename = f"nport_{year}q{quarter}.zip"
    url = f"{BASE_URL}/{filename}"
    out_dir = OUTPUT_DIR / f"year={year}" / f"quarter={quarter}"
    zip_path = out_dir / filename

    if zip_path.exists() and not force:
        logger.info("Already downloaded: %s", zip_path)
        return zip_path

    out_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Downloading %s", url)
    headers = {"User-Agent": USER_AGENT}

    resp = requests.get(url, headers=headers, stream=True, timeout=300)
    resp.raise_for_status()

    with open(zip_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1 << 20):
            f.write(chunk)

    logger.info("Downloaded %s (%d bytes)", zip_path, zip_path.stat().st_size)
    return zip_path


def extract_and_convert(zip_path: Path, year: int, quarter: int) -> None:
    """Extract TSV files from ZIP and convert to Parquet."""
    try:
        import pyarrow as pa
        import pyarrow.csv as pcsv
        import pyarrow.parquet as pq
    except ImportError:
        import duckdb
        _extract_with_duckdb(zip_path, year, quarter)
        return

    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".tsv"):
                continue
            table_name = Path(name).stem.upper()
            if table_name not in NPORT_TABLES:
                continue

            logger.info("Extracting %s", name)
            with zf.open(name) as tsv_file:
                data = tsv_file.read()

            table = pcsv.read_csv(
                io.BytesIO(data),
                parse_options=pcsv.ParseOptions(delimiter="\t"),
            )

            parquet_dir = OUTPUT_DIR / table_name.lower() / f"year={year}" / f"quarter={quarter}"
            parquet_dir.mkdir(parents=True, exist_ok=True)
            parquet_path = parquet_dir / f"{table_name.lower()}.parquet"
            pq.write_table(table, parquet_path)
            logger.info("Written %s (%d rows)", parquet_path, table.num_rows)

    # Rate limiting
    time.sleep(0.1)


def _extract_with_duckdb(zip_path: Path, year: int, quarter: int) -> None:
    """Fallback: use DuckDB to read TSV and write Parquet."""
    import duckdb

    conn = duckdb.connect(":memory:")
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".tsv"):
                continue
            table_name = Path(name).stem.upper()
            if table_name not in NPORT_TABLES:
                continue

            logger.info("Extracting %s (DuckDB)", name)
            with zf.open(name) as tsv_file:
                data = tsv_file.read()

            tmp_path = zip_path.parent / Path(name).name
            tmp_path.write_bytes(data)

            parquet_dir = OUTPUT_DIR / table_name.lower() / f"year={year}" / f"quarter={quarter}"
            parquet_dir.mkdir(parents=True, exist_ok=True)
            parquet_path = parquet_dir / f"{table_name.lower()}.parquet"

            conn.execute(f"""
                COPY (SELECT * FROM read_csv_auto('{tmp_path}', delim='\t'))
                TO '{parquet_path}' (FORMAT PARQUET)
            """)
            tmp_path.unlink()
            logger.info("Written %s", parquet_path)

    conn.close()
    time.sleep(0.1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest N-PORT data from SEC EDGAR")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--quarter", type=int, choices=[1, 2, 3, 4], required=True)
    parser.add_argument("--force", action="store_true", help="Re-download even if file exists")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    zip_path = download_quarter(args.year, args.quarter, force=args.force)
    extract_and_convert(zip_path, args.year, args.quarter)


if __name__ == "__main__":
    main()
