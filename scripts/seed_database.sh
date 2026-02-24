#!/usr/bin/env bash
# seed_database.sh — Orchestrate the full FundBench ingest pipeline.
#
# Usage:
#   ./scripts/seed_database.sh [--start-year 2022] [--end-year 2024]
#
# This script:
#   1. Downloads N-PORT, N-CEN, and XBRL data from SEC EDGAR
#   2. Downloads reference data (Treasury, H.15, OpenFIGI, Fama-French)
#   3. Builds the consolidated DuckDB database
#
# Prerequisites:
#   - Python 3.9+ with duckdb, requests, pyyaml installed
#   - SEC_USER_AGENT env var set (required by SEC EDGAR fair access policy)
#   - Optional: OPENFIGI_API_KEY for OpenFIGI lookups

set -euo pipefail

START_YEAR="${START_YEAR:-2022}"
END_YEAR="${END_YEAR:-2024}"

# Parse command-line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --start-year) START_YEAR="$2"; shift 2 ;;
        --end-year)   END_YEAR="$2";   shift 2 ;;
        -h|--help)
            echo "Usage: $0 [--start-year YYYY] [--end-year YYYY]"
            echo ""
            echo "Downloads SEC EDGAR data and builds the FundBench DuckDB database."
            echo ""
            echo "Options:"
            echo "  --start-year  First year to ingest (default: 2022)"
            echo "  --end-year    Last year to ingest (default: 2024)"
            echo ""
            echo "Environment variables:"
            echo "  SEC_USER_AGENT     Required. Your org and email for SEC fair access."
            echo "  OPENFIGI_API_KEY   Optional. API key for OpenFIGI CUSIP lookups."
            exit 0
            ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

# Validate SEC_USER_AGENT is set
if [[ -z "${SEC_USER_AGENT:-}" ]]; then
    echo "WARNING: SEC_USER_AGENT not set. Using default value."
    echo "Set SEC_USER_AGENT='YourOrg yourname@example.com' for SEC EDGAR compliance."
fi

echo "============================================"
echo "FundBench Data Ingest Pipeline"
echo "Date range: ${START_YEAR}Q1 – ${END_YEAR}Q4"
echo "============================================"
echo ""

# ── Step 1: N-PORT data ──────────────────────────────────────────
echo ">>> Step 1/5: Downloading N-PORT data..."
for year in $(seq "$START_YEAR" "$END_YEAR"); do
    for quarter in 1 2 3 4; do
        echo "  N-PORT ${year}Q${quarter}..."
        python -m ingest.nport_ingest --year "$year" --quarter "$quarter" || {
            echo "  WARNING: N-PORT ${year}Q${quarter} failed, continuing..."
        }
    done
done
echo ""

# ── Step 2: N-CEN data ──────────────────────────────────────────
echo ">>> Step 2/5: Downloading N-CEN data..."
for year in $(seq "$START_YEAR" "$END_YEAR"); do
    for quarter in 1 2 3 4; do
        echo "  N-CEN ${year}Q${quarter}..."
        python -m ingest.ncen_ingest --year "$year" --quarter "$quarter" || {
            echo "  WARNING: N-CEN ${year}Q${quarter} failed, continuing..."
        }
    done
done
echo ""

# ── Step 3: XBRL data ───────────────────────────────────────────
echo ">>> Step 3/5: Downloading XBRL data..."
for year in $(seq "$START_YEAR" "$END_YEAR"); do
    for quarter in 1 2 3 4; do
        echo "  XBRL ${year}Q${quarter}..."
        python -m ingest.xbrl_ingest --year "$year" --quarter "$quarter" || {
            echo "  WARNING: XBRL ${year}Q${quarter} failed, continuing..."
        }
    done
done
echo ""

# ── Step 4: Reference data ──────────────────────────────────────
echo ">>> Step 4/5: Downloading reference data..."
echo "  Treasury yield curves..."
python -m ingest.reference_ingest --source treasury --start-year "$START_YEAR" --end-year "$END_YEAR" || {
    echo "  WARNING: Treasury data failed, continuing..."
}

echo "  Fed H.15 rates..."
python -m ingest.reference_ingest --source h15 || {
    echo "  WARNING: H.15 data failed, continuing..."
}

echo "  OpenFIGI security master..."
python -m ingest.reference_ingest --source openfigi || {
    echo "  WARNING: OpenFIGI data failed, continuing..."
}

echo "  Fama-French factors..."
python -m ingest.reference_ingest --source fama-french || {
    echo "  WARNING: Fama-French data failed, continuing..."
}
echo ""

# ── Step 5: Build DuckDB ────────────────────────────────────────
echo ">>> Step 5/5: Building DuckDB database..."
python -m ingest.build_duckdb
echo ""

echo "============================================"
echo "Ingest pipeline complete!"
echo "Database: data/fundbench.duckdb"
echo "============================================"
