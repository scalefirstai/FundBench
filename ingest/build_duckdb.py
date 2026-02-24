#!/usr/bin/env python3
"""Build the consolidated DuckDB database from ingested Parquet files."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import duckdb

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
DB_PATH = DATA_DIR / "fundbench.duckdb"

# Mapping of logical view name → Parquet source patterns
VIEW_SOURCES = {
    "fund_reported_info": {
        "parquet_glob": "data/nport/fund_reported_info/**/fund_reported_info.parquet",
        "select": """
            SELECT
                ACCESSION_NO as accession_no,
                CAST(REPORT_PERIOD AS VARCHAR) as period_of_report,
                CAST(SERIES_ID AS VARCHAR) as series_id,
                CAST(SERIES_NAME AS VARCHAR) as series_name,
                CAST(TOTAL_ASSETS AS DOUBLE) as total_assets,
                CAST(NET_ASSETS AS DOUBLE) as net_assets,
                CAST(NET_ASSET_VAL AS DOUBLE) as net_asset_val,
                CAST(MON1_FLOW1 AS DOUBLE) as monthly_total_return_1,
                CAST(MON2_FLOW1 AS DOUBLE) as monthly_total_return_2,
                CAST(MON3_FLOW1 AS DOUBLE) as monthly_total_return_3,
                CAST(NET_REALIZE_GAIN_NONDERIV_MON1 AS DOUBLE) as net_realize_gain_nonderiv_mon1,
                CAST(NET_REALIZE_GAIN_NONDERIV_MON2 AS DOUBLE) as net_realize_gain_nonderiv_mon2,
                CAST(NET_REALIZE_GAIN_NONDERIV_MON3 AS DOUBLE) as net_realize_gain_nonderiv_mon3,
                CAST(BORROWING_PAY_WITHIN_1YR AS DOUBLE) as borrowing_pay_within_1yr
            FROM read_parquet('{glob}', union_by_name=true)
        """,
    },
    "investment_or_security": {
        "parquet_glob": "data/nport/investment_or_security/**/investment_or_security.parquet",
        "select": """
            SELECT
                ACCESSION_NO as accession_no,
                CAST(HOLDING_ID AS VARCHAR) as holding_id,
                CAST(ISSUER_NAME AS VARCHAR) as name,
                CAST(ISSUER_LEI AS VARCHAR) as lei,
                CAST(CUSIP AS VARCHAR) as cusip,
                CAST(ISIN AS VARCHAR) as isin,
                CAST(BALANCE AS DOUBLE) as balance,
                CAST(UNITS AS VARCHAR) as units,
                CAST(CURRENCY_CD AS VARCHAR) as currency_cd,
                CAST(EXCHANGE_RATE AS DOUBLE) as exchange_rate,
                CAST(VALUE_USD AS DOUBLE) as value_usd,
                CAST(PCT_VAL AS DOUBLE) as pct_val_fund,
                CAST(PAYOFF_PROFILE AS VARCHAR) as payoff_profile,
                CAST(ASSET_CAT AS VARCHAR) as asset_cat,
                CAST(ISSUER_CAT AS VARCHAR) as issuer_cat,
                CAST(INV_COUNTRY AS VARCHAR) as inv_country,
                CAST(FAIR_VAL_LEVEL AS VARCHAR) as fair_val_level,
                CAST(IS_RESTRICTED_SEC AS VARCHAR) as is_restricted_sec
            FROM read_parquet('{glob}', union_by_name=true)
        """,
    },
    "interest_rate_risk": {
        "parquet_glob": "data/nport/interest_rate_risk/**/interest_rate_risk.parquet",
        "select": """
            SELECT
                ACCESSION_NO as accession_no,
                CAST(CURRENCY_CD AS VARCHAR) as currency_cd,
                CAST(DV01 AS DOUBLE) as dv01,
                CAST(DVBP AS DOUBLE) as dvbp,
                CAST(INTRST_RATE_CHANGE_3MON_DV01 AS DOUBLE) as pct_change_3mo_up,
                CAST(INTRST_RATE_CHANGE_3MON_DV100 AS DOUBLE) as pct_change_3mo_down,
                CAST(INTRST_RATE_CHANGE_1YR_DV01 AS DOUBLE) as pct_change_1yr_up,
                CAST(INTRST_RATE_CHANGE_1YR_DV100 AS DOUBLE) as pct_change_1yr_down,
                CAST(INTRST_RATE_CHANGE_5YR_DV01 AS DOUBLE) as pct_change_5yr_up,
                CAST(INTRST_RATE_CHANGE_5YR_DV100 AS DOUBLE) as pct_change_5yr_down,
                CAST(INTRST_RATE_CHANGE_10YR_DV01 AS DOUBLE) as pct_change_10yr_up,
                CAST(INTRST_RATE_CHANGE_10YR_DV100 AS DOUBLE) as pct_change_10yr_down,
                CAST(INTRST_RATE_CHANGE_30YR_DV01 AS DOUBLE) as pct_change_30yr_up,
                CAST(INTRST_RATE_CHANGE_30YR_DV100 AS DOUBLE) as pct_change_30yr_down
            FROM read_parquet('{glob}', union_by_name=true)
        """,
    },
    "fund_structure": {
        "parquet_glob": "data/ncen/**/ncen_*.parquet",
        "select": """
            SELECT
                CAST(CIK AS VARCHAR) as cik,
                CAST(SERIES_ID AS VARCHAR) as series_id,
                CAST(REGISTRANT_NAME AS VARCHAR) as registrant_name,
                CAST(SERIES_NAME AS VARCHAR) as series_name,
                CAST(FISCAL_YEAR_END AS VARCHAR) as fiscal_year_end,
                CAST(FUND_TYPE AS VARCHAR) as fund_type,
                CAST(IS_MASTER_FUND AS VARCHAR) as is_master_fund,
                CAST(IS_FEEDER_FUND AS VARCHAR) as is_feeder_fund,
                CAST(CUSTODIAN_NAME AS VARCHAR) as custodian_name,
                CAST(TRANSFER_AGENT_NAME AS VARCHAR) as transfer_agent_name,
                CAST(INVESTMENT_ADVISER_NAME AS VARCHAR) as investment_adviser_name,
                CAST(TOTAL_NET_ASSETS_MON1 AS DOUBLE) as total_net_assets_mon1,
                CAST(TOTAL_NET_ASSETS_MON2 AS DOUBLE) as total_net_assets_mon2,
                CAST(TOTAL_NET_ASSETS_MON3 AS DOUBLE) as total_net_assets_mon3,
                CAST(TOTAL_NET_ASSETS_MON4 AS DOUBLE) as total_net_assets_mon4,
                CAST(TOTAL_NET_ASSETS_MON5 AS DOUBLE) as total_net_assets_mon5,
                CAST(TOTAL_NET_ASSETS_MON6 AS DOUBLE) as total_net_assets_mon6,
                CAST(TOTAL_NET_ASSETS_MON7 AS DOUBLE) as total_net_assets_mon7,
                CAST(TOTAL_NET_ASSETS_MON8 AS DOUBLE) as total_net_assets_mon8,
                CAST(TOTAL_NET_ASSETS_MON9 AS DOUBLE) as total_net_assets_mon9,
                CAST(TOTAL_NET_ASSETS_MON10 AS DOUBLE) as total_net_assets_mon10,
                CAST(TOTAL_NET_ASSETS_MON11 AS DOUBLE) as total_net_assets_mon11,
                CAST(TOTAL_NET_ASSETS_MON12 AS DOUBLE) as total_net_assets_mon12,
                CAST(HAS_SWING_PRICING AS VARCHAR) as has_swing_pricing,
                CAST(HAS_LIQUIDITY_FEE AS VARCHAR) as has_liquidity_fee
            FROM read_parquet('{glob}', union_by_name=true)
        """,
    },
    "security_master": {
        "parquet_glob": "data/reference/security_master.parquet",
        "select": """
            SELECT
                CAST(cusip AS VARCHAR) as cusip,
                CAST(NULL AS VARCHAR) as isin,
                CAST(figi AS VARCHAR) as figi,
                CAST(NULL AS VARCHAR) as sedol,
                CAST(name AS VARCHAR) as name,
                CAST(NULL AS VARCHAR) as issuer,
                CAST(securityType AS VARCHAR) as asset_class,
                CAST(NULL AS VARCHAR) as sector,
                CAST(NULL AS VARCHAR) as country_of_risk,
                CAST(NULL AS VARCHAR) as currency,
                CAST(exchCode AS VARCHAR) as exchange
            FROM read_parquet('{glob}')
        """,
    },
    "yield_curves": {
        "parquet_glob": "data/reference/yield_curves.parquet",
        "select": """
            SELECT
                CAST(record_date AS VARCHAR) as date,
                NULL::DOUBLE as maturity_1mo,
                NULL::DOUBLE as maturity_3mo,
                NULL::DOUBLE as maturity_6mo,
                NULL::DOUBLE as maturity_1yr,
                NULL::DOUBLE as maturity_2yr,
                NULL::DOUBLE as maturity_5yr,
                NULL::DOUBLE as maturity_10yr,
                NULL::DOUBLE as maturity_30yr
            FROM read_parquet('{glob}')
        """,
    },
    "fx_rates": {
        "parquet_glob": "data/reference/fx_rates.parquet",
        "select": """
            SELECT *
            FROM read_parquet('{glob}')
        """,
    },
}

# Indexes to create for efficient queries
VIEW_INDEXES = {
    "fund_reported_info": [
        ("idx_fri_accession", "accession_no"),
        ("idx_fri_period_series", "period_of_report, series_id"),
    ],
    "investment_or_security": [
        ("idx_ios_accession", "accession_no"),
        ("idx_ios_cusip", "cusip"),
        ("idx_ios_accession_holding", "accession_no, holding_id"),
    ],
    "interest_rate_risk": [
        ("idx_irr_accession", "accession_no"),
    ],
    "fund_structure": [
        ("idx_fs_series_id", "series_id"),
        ("idx_fs_cik", "cik"),
    ],
    "security_master": [
        ("idx_sm_cusip", "cusip"),
    ],
    "yield_curves": [
        ("idx_yc_date", "date"),
    ],
    "fx_rates": [
        ("idx_fx_date", "date"),
    ],
}


def build_database(db_path: Path, data_dir: Path, skip_missing: bool = True) -> None:
    """Build the consolidated DuckDB database from Parquet files."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing database to rebuild from scratch
    if db_path.exists():
        db_path.unlink()
        logger.info("Removed existing database: %s", db_path)

    conn = duckdb.connect(str(db_path))

    for view_name, source in VIEW_SOURCES.items():
        glob_pattern = source["parquet_glob"]
        select_sql = source["select"].strip()

        # Check if Parquet files exist
        from glob import glob as globfn
        matches = globfn(glob_pattern, recursive=True)
        if not matches:
            if skip_missing:
                logger.warning("No Parquet files for '%s' at %s — skipping", view_name, glob_pattern)
                continue
            else:
                raise FileNotFoundError(f"No Parquet files found for '{view_name}' at {glob_pattern}")

        logger.info("Creating table '%s' from %d Parquet file(s)", view_name, len(matches))
        create_sql = f"CREATE TABLE {view_name} AS {select_sql.format(glob=glob_pattern)}"

        try:
            conn.execute(create_sql)
            row_count = conn.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]
            logger.info("  → %s: %d rows", view_name, row_count)
        except Exception as e:
            logger.warning("Failed to create table '%s': %s", view_name, e)
            if not skip_missing:
                raise
            continue

    # Create indexes
    for view_name, indexes in VIEW_INDEXES.items():
        try:
            conn.execute(f"SELECT 1 FROM {view_name} LIMIT 0")
        except duckdb.CatalogException:
            continue

        for idx_name, idx_cols in indexes:
            try:
                conn.execute(f"CREATE INDEX {idx_name} ON {view_name} ({idx_cols})")
                logger.info("  Created index %s on %s(%s)", idx_name, view_name, idx_cols)
            except Exception as e:
                logger.warning("  Index %s failed: %s", idx_name, e)

    # Print summary
    logger.info("\n=== Database Summary ===")
    for view_name in VIEW_SOURCES:
        try:
            row_count = conn.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]
            logger.info("  %s: %d rows", view_name, row_count)
        except duckdb.CatalogException:
            logger.info("  %s: (not created)", view_name)

    conn.close()
    logger.info("Database written to %s (%.1f MB)", db_path, db_path.stat().st_size / (1024 * 1024))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FundBench DuckDB database from Parquet files")
    parser.add_argument("--db-path", type=Path, default=DB_PATH, help="Output database path")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="Root data directory")
    parser.add_argument("--strict", action="store_true", help="Fail on missing Parquet files instead of skipping")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    build_database(args.db_path, args.data_dir, skip_missing=not args.strict)


if __name__ == "__main__":
    main()
