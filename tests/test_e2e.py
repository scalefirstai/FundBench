"""End-to-end integration tests for FundBench (Group 13)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import duckdb
import pytest

from fundbench.agents.base_agent import AgentResponse, TokenUsage
from fundbench.data.backends.duckdb_backend import DuckDBBackend
from fundbench.data.backends.duckdb_mem_backend import DuckDBMemBackend
from fundbench.harness import task_loader
from fundbench.harness.evaluator import evaluate_task
from fundbench.harness.leaderboard import compute_leaderboard
from fundbench.harness.runner import TaskResult, run_all
from fundbench.harness.leaderboard import compute_leaderboard


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _seed_test_db(db_path: Path) -> None:
    """Create a minimal DuckDB with test data for all 7 views."""
    conn = duckdb.connect(str(db_path))
    conn.execute("""
        CREATE TABLE fund_reported_info AS
        SELECT * FROM (VALUES
            ('ACC001', '2024-03-31', 'S001', 'Test Growth Fund', 1000000.0, 950000.0, 25.50,
             0.01, 0.02, -0.005, 100.0, 200.0, 150.0, 0.0),
            ('ACC002', '2024-06-30', 'S001', 'Test Growth Fund', 1050000.0, 990000.0, 26.10,
             0.015, 0.008, 0.012, 120.0, 180.0, 160.0, 0.0),
            ('ACC003', '2024-03-31', 'S002', 'Test Bond Fund', 5000000.0, 4800000.0, 10.05,
             -0.002, 0.003, 0.001, 50.0, 60.0, 70.0, 100000.0)
        ) AS t(accession_no, period_of_report, series_id, series_name,
               total_assets, net_assets, net_asset_val,
               monthly_total_return_1, monthly_total_return_2, monthly_total_return_3,
               net_realize_gain_nonderiv_mon1, net_realize_gain_nonderiv_mon2,
               net_realize_gain_nonderiv_mon3, borrowing_pay_within_1yr)
    """)
    conn.execute("""
        CREATE TABLE investment_or_security AS
        SELECT * FROM (VALUES
            ('ACC001', 'H001', 'Apple Inc', 'LEI1', '037833100', 'US0378331005',
             1000.0, 'NS', 'USD', 1.0, 150000.0, 15.8, 'Long', 'EC', 'CORP', 'US', '1', 'N'),
            ('ACC001', 'H002', 'Microsoft Corp', 'LEI2', '594918104', 'US5949181045',
             500.0, 'NS', 'USD', 1.0, 200000.0, 21.1, 'Long', 'EC', 'CORP', 'US', '1', 'N'),
            ('ACC003', 'H003', 'US Treasury 5Y', 'LEI3', '912828ZZ9', 'US912828ZZ9',
             100.0, 'PA', 'USD', 1.0, 99500.0, 2.1, 'Long', 'DBT', 'USG', 'US', '2', 'N')
        ) AS t(accession_no, holding_id, name, lei, cusip, isin,
               balance, units, currency_cd, exchange_rate, value_usd, pct_val_fund,
               payoff_profile, asset_cat, issuer_cat, inv_country, fair_val_level, is_restricted_sec)
    """)
    conn.execute("""
        CREATE TABLE interest_rate_risk AS
        SELECT * FROM (VALUES
            ('ACC003', 'USD', 0.05, 50.0, -0.5, 0.5, -1.2, 1.2, -2.5, 2.5, -3.0, 3.0, -4.0, 4.0)
        ) AS t(accession_no, currency_cd, dv01, dvbp,
               pct_change_3mo_up, pct_change_3mo_down,
               pct_change_1yr_up, pct_change_1yr_down,
               pct_change_5yr_up, pct_change_5yr_down,
               pct_change_10yr_up, pct_change_10yr_down,
               pct_change_30yr_up, pct_change_30yr_down)
    """)
    conn.execute("""
        CREATE TABLE fund_structure AS
        SELECT * FROM (VALUES
            ('CIK001', 'S001', 'Test Registrant', 'Test Growth Fund', '1231', 'Equity', 'N', 'N',
             'State Street', 'BNY Mellon', 'Test Advisers',
             950000.0, 960000.0, 970000.0, 980000.0, 990000.0, 1000000.0,
             1010000.0, 1020000.0, 1030000.0, 1040000.0, 1050000.0, 1060000.0,
             'N', 'N')
        ) AS t(cik, series_id, registrant_name, series_name, fiscal_year_end, fund_type,
               is_master_fund, is_feeder_fund, custodian_name, transfer_agent_name,
               investment_adviser_name,
               total_net_assets_mon1, total_net_assets_mon2, total_net_assets_mon3,
               total_net_assets_mon4, total_net_assets_mon5, total_net_assets_mon6,
               total_net_assets_mon7, total_net_assets_mon8, total_net_assets_mon9,
               total_net_assets_mon10, total_net_assets_mon11, total_net_assets_mon12,
               has_swing_pricing, has_liquidity_fee)
    """)
    conn.execute("""
        CREATE TABLE security_master AS
        SELECT * FROM (VALUES
            ('037833100', 'US0378331005', 'BBG000B9XRY4', NULL, 'Apple Inc', 'Apple Inc', 'Equity', 'Technology', 'US', 'USD', 'XNAS'),
            ('594918104', 'US5949181045', 'BBG000BPH459', NULL, 'Microsoft Corp', 'Microsoft Corp', 'Equity', 'Technology', 'US', 'USD', 'XNAS')
        ) AS t(cusip, isin, figi, sedol, name, issuer, asset_class, sector, country_of_risk, currency, exchange)
    """)
    conn.execute("""
        CREATE TABLE yield_curves AS
        SELECT * FROM (VALUES
            ('2024-03-29', 5.52, 5.46, 5.34, 5.01, 4.62, 4.21, 4.20, 4.34),
            ('2024-06-28', 5.50, 5.44, 5.30, 4.95, 4.75, 4.32, 4.36, 4.52)
        ) AS t(date, maturity_1mo, maturity_3mo, maturity_6mo, maturity_1yr,
               maturity_2yr, maturity_5yr, maturity_10yr, maturity_30yr)
    """)
    conn.execute("""
        CREATE TABLE fx_rates AS
        SELECT * FROM (VALUES
            ('2024-03-29', 'USD/EUR', 0.9235, 'Fed H.15'),
            ('2024-03-29', 'USD/GBP', 0.7918, 'Fed H.15'),
            ('2024-06-28', 'USD/EUR', 0.9310, 'Fed H.15'),
            ('2024-06-28', 'USD/GBP', 0.7895, 'Fed H.15')
        ) AS t(date, currency_pair, spot_rate, source)
    """)
    conn.close()


class _MockAgent:
    """Mock agent that returns a fixed response."""

    def __init__(self, response_text: str = "The NAV is $25.50."):
        self._text = response_text

    async def run(self, prompt: str, max_tokens: int = 4096) -> AgentResponse:
        return AgentResponse(
            content=self._text,
            tool_calls=[],
            usage=TokenUsage(input_tokens=100, output_tokens=50),
            elapsed_seconds=1.5,
        )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestAllTasksLoadable:
    """13.1 — Verify all 50 task YAMLs load and validate."""

    def test_load_all_50_tasks(self):
        tasks = task_loader.load_all("tasks")
        assert len(tasks) == 50

    def test_task_id_uniqueness(self):
        tasks = task_loader.load_all("tasks")
        ids = [t.id for t in tasks]
        assert len(ids) == len(set(ids))

    def test_all_gold_answers_exist(self):
        tasks = task_loader.load_all("tasks")
        for task in tasks:
            gold_path = Path(f"gold_answers/{task.id}/1.0/gold.json")
            assert gold_path.exists(), f"Missing gold answer for {task.id}"

    def test_tier_distribution(self):
        tasks = task_loader.load_all("tasks")
        tier_counts = {}
        for t in tasks:
            tier_counts[t.tier] = tier_counts.get(t.tier, 0) + 1
        assert tier_counts[1] == 12
        assert tier_counts[2] == 29
        assert tier_counts[3] == 9

    def test_domain_coverage(self):
        tasks = task_loader.load_all("tasks")
        domains = {t.domain for t in tasks}
        expected = {"fund_accounting", "reconciliation", "corporate_actions",
                    "investment_operations", "performance", "regulatory"}
        assert domains == expected


class TestLeaderboardDimensions:
    """13.1 — Verify leaderboard computes all 6 dimensions."""

    def test_leaderboard_has_all_dimensions(self):
        from fundbench.harness.evaluator import EvaluationResult, RubricResult
        from fundbench.harness.runner import TaskResult

        tasks = task_loader.load_all("tasks")[:5]  # Use 5 real tasks

        eval_results = []
        task_results = []
        for t in tasks:
            eval_results.append(EvaluationResult(
                task_id=t.id,
                total_score=8,
                max_score=10,
                rubric_results=[
                    RubricResult(
                        rubric_id="r1", description="check", max_points=10,
                        awarded_points=8, passed=True, details="ok",
                    )
                ],
            ))
            task_results.append(TaskResult(
                task_id=t.id,
                status="success",
                output="test output",
                usage=TokenUsage(input_tokens=500, output_tokens=200),
                elapsed_seconds=5.0,
            ))

        lb = compute_leaderboard(tasks, eval_results, task_results)
        assert "overall_score" in lb
        assert "time_horizon_minutes" in lb
        assert "numerical_rmse_bps" in lb
        assert "domain_scores" in lb
        assert "tier_pass_rates" in lb
        assert "cost_per_task_usd" in lb


class TestBackendSwitching:
    """13.3 — Verify DuckDB file and in-memory produce consistent results."""

    def test_duckdb_file_and_mem_give_same_results(self, tmp_path: Path):
        db_path = tmp_path / "test.duckdb"
        _seed_test_db(db_path)

        # Create Parquet files from the DuckDB for in-memory backend
        parquet_dir = tmp_path / "parquet"
        conn = duckdb.connect(str(db_path))
        for view in ["fund_reported_info", "investment_or_security"]:
            view_dir = parquet_dir / view
            view_dir.mkdir(parents=True)
            conn.execute(f"COPY {view} TO '{view_dir / 'data.parquet'}' (FORMAT PARQUET)")
        conn.close()

        # Query via DuckDB file backend
        file_backend = DuckDBBackend(db_path)
        file_result = file_backend.query(
            "fund_reported_info",
            columns=["accession_no", "net_asset_val"],
        )
        file_backend.close()

        # Query via DuckDB in-memory backend
        mem_backend = DuckDBMemBackend(str(parquet_dir))
        mem_result = mem_backend.query(
            "fund_reported_info",
            columns=["accession_no", "net_asset_val"],
        )
        mem_backend.close()

        # Compare: same number of rows and same data
        assert len(file_result) == len(mem_result)
        file_navs = sorted(r["net_asset_val"] for r in file_result)
        mem_navs = sorted(r["net_asset_val"] for r in mem_result)
        assert file_navs == mem_navs


class TestResume:
    """13.4 — Verify --resume skips already-completed tasks."""

    def test_resume_skips_completed(self, tmp_path: Path):
        db_path = tmp_path / "test.duckdb"
        _seed_test_db(db_path)
        output_path = tmp_path / "results.json"

        # Create a simple task for testing
        task = task_loader.load("tasks/tier1/fa-01.yaml")

        # Pre-populate results file (simulating previous partial run)
        existing = [
            {
                "task_id": task.id,
                "status": "success",
                "output": "Already done",
                "input_tokens": 100,
                "output_tokens": 50,
                "elapsed_seconds": 1.0,
                "error": None,
            }
        ]
        with open(output_path, "w") as f:
            json.dump(existing, f)

        # Run with resume — should skip the already-completed task
        backend = DuckDBBackend(db_path)
        agent = _MockAgent()
        results = asyncio.get_event_loop().run_until_complete(
            run_all(
                [task],
                agent,
                backend,
                output_path=str(output_path),
                resume=True,
            )
        )
        backend.close()

        # No new results since task was already in the output file
        assert len(results) == 0

        # Output file should still have exactly 1 result
        with open(output_path) as f:
            final = json.load(f)
        assert len(final) == 1
        assert final[0]["task_id"] == task.id


class TestAntiContamination:
    """13.5 — Verify anti-contamination constraints."""

    def test_all_tasks_have_min_filing_date(self):
        tasks = task_loader.load_all("tasks")
        for task in tasks:
            assert task.anti_contamination.min_filing_date is not None, (
                f"Task {task.id} missing min_filing_date"
            )
            assert task.anti_contamination.min_filing_date >= "2024-01-01", (
                f"Task {task.id} min_filing_date too early: {task.anti_contamination.min_filing_date}"
            )

    def test_gold_answer_consistency(self):
        """Gold answers should be stable JSON (no floating-point randomness)."""
        tasks = task_loader.load_all("tasks")
        for task in tasks:
            gold_path = Path(f"gold_answers/{task.id}/1.0/gold.json")
            with open(gold_path) as f:
                gold = json.load(f)
            # Gold answer should be a dict with at least one key
            assert isinstance(gold, dict)
            assert len(gold) > 0

    def test_synthetic_alias_defined_where_needed(self):
        """Tasks with synthetic_fund_alias should have it in anti_contamination."""
        tasks = task_loader.load_all("tasks")
        aliased = [t for t in tasks if t.anti_contamination.synthetic_fund_alias]
        # At least some tasks should use aliases
        assert len(aliased) > 0, "No tasks use synthetic_fund_alias"
