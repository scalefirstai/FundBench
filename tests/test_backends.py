"""Tests for backend protocol compliance and shared data layer."""

from __future__ import annotations

import pytest

from fundbench.data.schema import (
    VIEW_DEFINITIONS,
    ViewNotFoundError,
    get_view_columns,
    get_view_definition,
    validate_columns,
    validate_view_name,
)
from fundbench.data.backends.base import (
    ConfigurationError,
    DataBackend,
    FilterClause,
    ParameterResolutionError,
    resolve_filters,
)


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


class TestViewDefinitions:
    """Verify logical view definitions are complete and consistent."""

    EXPECTED_VIEWS = {
        "fund_reported_info",
        "investment_or_security",
        "interest_rate_risk",
        "fund_structure",
        "security_master",
        "yield_curves",
        "fx_rates",
    }

    def test_all_seven_views_defined(self):
        assert set(VIEW_DEFINITIONS.keys()) == self.EXPECTED_VIEWS

    def test_each_view_has_columns(self):
        for name, defn in VIEW_DEFINITIONS.items():
            assert len(defn.columns) > 0, f"{name} has no columns"

    def test_each_view_has_primary_key(self):
        for name, defn in VIEW_DEFINITIONS.items():
            assert len(defn.primary_key) > 0, f"{name} has no primary key"
            col_names = {c.name for c in defn.columns}
            for pk in defn.primary_key:
                assert pk in col_names, f"{name}: PK column '{pk}' not in columns"

    def test_each_view_has_default_sort(self):
        for name, defn in VIEW_DEFINITIONS.items():
            assert len(defn.default_sort) > 0, f"{name} has no default_sort"

    def test_primary_key_columns_not_nullable(self):
        for name, defn in VIEW_DEFINITIONS.items():
            pk_set = set(defn.primary_key)
            for col in defn.columns:
                if col.name in pk_set:
                    assert not col.nullable, (
                        f"{name}.{col.name} is a PK column but is nullable"
                    )

    def test_get_view_columns_returns_names(self):
        cols = get_view_columns("fx_rates")
        assert cols == ["date", "currency_pair", "spot_rate", "source"]

    def test_validate_view_name_raises(self):
        with pytest.raises(ViewNotFoundError, match="nonexistent"):
            validate_view_name("nonexistent")

    def test_validate_columns_raises_for_bad_column(self):
        with pytest.raises(ValueError, match="Invalid column"):
            validate_columns("fx_rates", ["date", "bogus_col"])

    def test_fund_reported_info_columns(self):
        """Verify fund_reported_info matches spec §3.2."""
        cols = get_view_columns("fund_reported_info")
        expected = [
            "accession_no", "period_of_report", "series_id", "series_name",
            "total_assets", "net_assets", "net_asset_val",
            "monthly_total_return_1", "monthly_total_return_2", "monthly_total_return_3",
            "net_realize_gain_nonderiv_mon1", "net_realize_gain_nonderiv_mon2",
            "net_realize_gain_nonderiv_mon3", "borrowing_pay_within_1yr",
        ]
        assert cols == expected

    def test_investment_or_security_columns(self):
        cols = get_view_columns("investment_or_security")
        assert "accession_no" in cols
        assert "holding_id" in cols
        assert "value_usd" in cols
        assert "fair_val_level" in cols


# ---------------------------------------------------------------------------
# FilterClause tests
# ---------------------------------------------------------------------------


class TestFilterClause:
    def test_valid_operators(self):
        for op in ("eq", "gte", "lte", "in", "like"):
            fc = FilterClause(column="x", op=op, value="v")
            assert fc.op == op

    def test_invalid_operator_raises(self):
        with pytest.raises(ValueError, match="Unsupported filter operator"):
            FilterClause(column="x", op="between", value="v")

    def test_resolve_simple_filters(self):
        clauses = resolve_filters({"series_id": "S000002848", "period_of_report": "2024-09-30"})
        assert len(clauses) == 2
        assert all(c.op == "eq" for c in clauses)

    def test_resolve_range_filters(self):
        clauses = resolve_filters({"total_assets": {"gte": 1000, "lte": 5000}})
        assert len(clauses) == 2
        ops = {c.op for c in clauses}
        assert ops == {"gte", "lte"}

    def test_resolve_skips_join_key(self):
        clauses = resolve_filters({"join": "fund_reported_info.accession_no", "x": 1})
        assert len(clauses) == 1
        assert clauses[0].column == "x"


# ---------------------------------------------------------------------------
# DataBackend protocol structural tests
# ---------------------------------------------------------------------------


class TestDataBackendProtocol:
    def test_duckdb_backend_is_protocol_compliant(self):
        from fundbench.data.backends.duckdb_backend import DuckDBBackend
        assert issubclass(DuckDBBackend, DataBackend)

    def test_duckdb_mem_backend_is_protocol_compliant(self):
        from fundbench.data.backends.duckdb_mem_backend import DuckDBMemBackend
        assert issubclass(DuckDBMemBackend, DataBackend)

    def test_motherduck_backend_is_protocol_compliant(self):
        from fundbench.data.backends.motherduck_backend import MotherDuckBackend
        assert issubclass(MotherDuckBackend, DataBackend)

    def test_postgres_backend_is_protocol_compliant(self):
        from fundbench.data.backends.postgres_backend import PostgresBackend
        assert issubclass(PostgresBackend, DataBackend)


# ---------------------------------------------------------------------------
# Context factory tests
# ---------------------------------------------------------------------------


class TestGetBackend:
    def test_default_is_duckdb(self, monkeypatch, tmp_path):
        from fundbench.data import context

        context.reset_backend()
        monkeypatch.delenv("FUNDBENCH_BACKEND", raising=False)
        monkeypatch.setenv("FUNDBENCH_DUCKDB_PATH", str(tmp_path / "test.duckdb"))
        backend = context.get_backend()
        assert type(backend).__name__ == "DuckDBBackend"
        context.reset_backend()

    def test_unknown_backend_raises(self, monkeypatch):
        from fundbench.data import context

        context.reset_backend()
        monkeypatch.setenv("FUNDBENCH_BACKEND", "redis")
        with pytest.raises(ConfigurationError, match="Unknown backend"):
            context.get_backend()
        context.reset_backend()

    def test_singleton_caching(self, monkeypatch, tmp_path):
        from fundbench.data import context

        context.reset_backend()
        monkeypatch.setenv("FUNDBENCH_BACKEND", "duckdb")
        monkeypatch.setenv("FUNDBENCH_DUCKDB_PATH", str(tmp_path / "test.duckdb"))
        b1 = context.get_backend()
        b2 = context.get_backend()
        assert b1 is b2
        context.reset_backend()

    def test_motherduck_requires_token(self, monkeypatch):
        from fundbench.data import context

        context.reset_backend()
        monkeypatch.setenv("FUNDBENCH_BACKEND", "motherduck")
        monkeypatch.delenv("MOTHERDUCK_TOKEN", raising=False)
        with pytest.raises(ConfigurationError, match="MOTHERDUCK_TOKEN"):
            context.get_backend()
        context.reset_backend()

    def test_postgres_requires_url(self, monkeypatch):
        from fundbench.data import context

        context.reset_backend()
        monkeypatch.setenv("FUNDBENCH_BACKEND", "postgres")
        monkeypatch.delenv("DATABASE_URL", raising=False)
        with pytest.raises(ConfigurationError, match="DATABASE_URL"):
            context.get_backend()
        context.reset_backend()
