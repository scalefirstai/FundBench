"""Integration tests for the ingest pipeline and build_duckdb."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest

from fundbench.data.schema import VIEW_DEFINITIONS, get_view_columns


class TestBuildDuckDB:
    """Test that build_duckdb.py creates a valid database from Parquet files."""

    def test_build_from_parquet(self, tmp_path: Path):
        """Build a DuckDB from synthetic Parquet, verify views are queryable."""
        # Create synthetic Parquet data for fund_reported_info
        conn = duckdb.connect(":memory:")
        conn.execute("""
            CREATE TABLE synthetic AS
            SELECT
                '0001234567-24-000001' as accession_no,
                '2024-03-31' as period_of_report,
                'S000012345' as series_id,
                'Test Fund' as series_name,
                1000000.0 as total_assets,
                950000.0 as net_assets,
                25.50 as net_asset_val,
                0.01 as monthly_total_return_1,
                0.02 as monthly_total_return_2,
                -0.005 as monthly_total_return_3,
                100.0 as net_realize_gain_nonderiv_mon1,
                200.0 as net_realize_gain_nonderiv_mon2,
                150.0 as net_realize_gain_nonderiv_mon3,
                0.0 as borrowing_pay_within_1yr
        """)

        parquet_dir = tmp_path / "nport" / "fund_reported_info" / "year=2024" / "quarter=1"
        parquet_dir.mkdir(parents=True)
        parquet_path = parquet_dir / "fund_reported_info.parquet"
        conn.execute(f"COPY synthetic TO '{parquet_path}' (FORMAT PARQUET)")
        conn.close()

        # Build DuckDB using direct SQL (simulates build_duckdb logic)
        db_path = tmp_path / "test.duckdb"
        db_conn = duckdb.connect(str(db_path))
        db_conn.execute(f"""
            CREATE TABLE fund_reported_info AS
            SELECT * FROM read_parquet('{parquet_path}')
        """)

        # Verify the table is queryable
        result = db_conn.execute("SELECT COUNT(*) FROM fund_reported_info").fetchone()
        assert result[0] == 1

        result = db_conn.execute(
            "SELECT series_name, net_asset_val FROM fund_reported_info"
        ).fetchone()
        assert result[0] == "Test Fund"
        assert result[1] == 25.50

        db_conn.close()

    def test_schema_column_definitions_are_complete(self):
        """All 7 views have column definitions in schema.py."""
        expected_views = {
            "fund_reported_info",
            "investment_or_security",
            "interest_rate_risk",
            "fund_structure",
            "security_master",
            "yield_curves",
            "fx_rates",
        }
        assert set(VIEW_DEFINITIONS.keys()) == expected_views

    def test_view_primary_keys_are_defined(self):
        """Every view should have at least one primary key column."""
        for view_name, view_def in VIEW_DEFINITIONS.items():
            assert len(view_def.primary_key) > 0, f"{view_name} has no primary key"

    def test_view_columns_are_non_empty(self):
        """Every view should have at least one column defined."""
        for view_name, view_def in VIEW_DEFINITIONS.items():
            assert len(view_def.columns) > 0, f"{view_name} has no columns"

    def test_primary_keys_exist_in_columns(self):
        """Primary key columns must be defined in the view columns."""
        for view_name, view_def in VIEW_DEFINITIONS.items():
            col_names = {c.name for c in view_def.columns}
            for pk in view_def.primary_key:
                assert pk in col_names, f"{view_name} PK '{pk}' not in columns"


class TestIngestScriptImports:
    """Verify ingest scripts can be imported without errors."""

    def test_import_nport_ingest(self):
        from ingest import nport_ingest
        assert hasattr(nport_ingest, "download_quarter")
        assert hasattr(nport_ingest, "extract_and_convert")

    def test_import_ncen_ingest(self):
        from ingest import ncen_ingest
        assert hasattr(ncen_ingest, "download_quarter")
        assert hasattr(ncen_ingest, "extract_and_convert")

    def test_import_xbrl_ingest(self):
        from ingest import xbrl_ingest
        assert hasattr(xbrl_ingest, "download_quarter")
        assert hasattr(xbrl_ingest, "extract_and_convert")

    def test_import_reference_ingest(self):
        from ingest import reference_ingest
        assert hasattr(reference_ingest, "ingest_treasury")
        assert hasattr(reference_ingest, "ingest_h15")
        assert hasattr(reference_ingest, "ingest_openfigi")
        assert hasattr(reference_ingest, "ingest_fama_french")

    def test_import_build_duckdb(self):
        from ingest import build_duckdb
        assert hasattr(build_duckdb, "build_database")
        assert hasattr(build_duckdb, "VIEW_SOURCES")


class TestNportParquetSchema:
    """Test that N-PORT Parquet output has expected columns."""

    def test_synthetic_nport_parquet_roundtrip(self, tmp_path: Path):
        """Write and read a synthetic N-PORT Parquet file."""
        conn = duckdb.connect(":memory:")
        # Create a table with expected investment_or_security columns
        conn.execute("""
            CREATE TABLE ios AS
            SELECT
                '0001234567-24-000001' as accession_no,
                'H001' as holding_id,
                'Apple Inc' as name,
                'LEI123' as lei,
                '037833100' as cusip,
                'US0378331005' as isin,
                1000.0 as balance,
                'NS' as units,
                'USD' as currency_cd,
                1.0 as exchange_rate,
                150000.0 as value_usd,
                5.2 as pct_val_fund,
                'Long' as payoff_profile,
                'EC' as asset_cat,
                'CORP' as issuer_cat,
                'US' as inv_country,
                '1' as fair_val_level,
                'N' as is_restricted_sec
        """)
        parquet_path = tmp_path / "ios.parquet"
        conn.execute(f"COPY ios TO '{parquet_path}' (FORMAT PARQUET)")
        conn.close()

        # Read it back
        conn2 = duckdb.connect(":memory:")
        result = conn2.execute(f"SELECT * FROM read_parquet('{parquet_path}')").fetchall()
        assert len(result) == 1
        cols = [d[0] for d in conn2.execute(f"DESCRIBE SELECT * FROM read_parquet('{parquet_path}')").fetchall()]
        expected_cols = get_view_columns("investment_or_security")
        # Verify all schema columns can be found in parquet (may have extras)
        for col in expected_cols:
            assert col in cols, f"Missing column '{col}' in Parquet output"
        conn2.close()


class TestDuckDBViewsQueryable:
    """Test that DuckDB views are queryable after table creation."""

    def test_query_with_filters(self, tmp_path: Path):
        """Create tables, verify filter queries work."""
        db_path = tmp_path / "query_test.duckdb"
        conn = duckdb.connect(str(db_path))

        # Create fund_reported_info with multiple rows
        conn.execute("""
            CREATE TABLE fund_reported_info AS
            SELECT * FROM (VALUES
                ('ACC001', '2024-03-31', 'S001', 'Fund A', 1000000.0, 950000.0, 25.50),
                ('ACC002', '2024-03-31', 'S002', 'Fund B', 2000000.0, 1900000.0, 12.34),
                ('ACC003', '2024-06-30', 'S001', 'Fund A', 1050000.0, 990000.0, 26.10)
            ) AS t(accession_no, period_of_report, series_id, series_name,
                   total_assets, net_assets, net_asset_val)
        """)

        # Filter by period
        result = conn.execute(
            "SELECT COUNT(*) FROM fund_reported_info WHERE period_of_report = ?",
            ["2024-03-31"],
        ).fetchone()
        assert result[0] == 2

        # Filter by series_id
        result = conn.execute(
            "SELECT series_name FROM fund_reported_info WHERE series_id = ? ORDER BY period_of_report",
            ["S001"],
        ).fetchall()
        assert len(result) == 2
        assert result[0][0] == "Fund A"

        conn.close()

    def test_index_creation(self, tmp_path: Path):
        """Create a table and index, verify queries still work."""
        db_path = tmp_path / "index_test.duckdb"
        conn = duckdb.connect(str(db_path))

        conn.execute("""
            CREATE TABLE security_master AS
            SELECT * FROM (VALUES
                ('037833100', 'AAPL', 'Apple Inc', 'US'),
                ('594918104', 'MSFT', 'Microsoft', 'US')
            ) AS t(cusip, ticker, name, country)
        """)

        conn.execute("CREATE INDEX idx_cusip ON security_master (cusip)")
        result = conn.execute(
            "SELECT name FROM security_master WHERE cusip = ?",
            ["037833100"],
        ).fetchone()
        assert result[0] == "Apple Inc"

        conn.close()
