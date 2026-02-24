"""Tests for task loader, context injector, and prompt rendering."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from fundbench.harness.models import (
    DataRequirement,
    Evaluation,
    GoldAnswer,
    ParameterResolutionError,
    RubricItem,
    TaskDefinition,
)
from fundbench.harness.task_loader import load, load_all
from fundbench.harness.models import TaskValidationError
from fundbench.harness.context_injector import resolve_data, enforce_min_filing_date
from fundbench.harness.prompt_renderer import render_prompt


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _sample_task_dict() -> dict:
    return {
        "id": "FA-01",
        "version": "1.0",
        "tier": 1,
        "domain": "fund_accounting",
        "skill": "nav_cross_verification",
        "title": "NAV Cross-Verification",
        "human_time_minutes": 15,
        "task_prompt": "Verify the NAV for {{ fund_reported_info[0].series_name }}.",
        "data_requirements": [
            {"view": "fund_reported_info", "filter": {"series_id": "${SID}"}, "columns": ["series_name", "net_assets"]},
        ],
        "task_params": {"SID": "S000002848"},
        "gold_answers": {
            "nav_delta": {"type": "scalar", "expected": 50000.0, "tolerance_abs": 100.0},
        },
        "evaluation": {
            "method": "rubric_decomposed",
            "max_score": 10,
            "rubrics": [
                {"id": "r1", "description": "Position sum", "points": 5, "auto_gradeable": True, "checks": ["nav_delta <= 100"]},
                {"id": "r2", "description": "Classification", "points": 5, "auto_gradeable": False},
            ],
        },
        "anti_contamination": {
            "min_filing_date": "2024-01-01",
            "synthetic_fund_alias": "TestFund Equity",
        },
    }


# ---------------------------------------------------------------------------
# Task loader tests
# ---------------------------------------------------------------------------


class TestTaskLoader:
    def test_load_valid_yaml(self, tmp_path: Path):
        task_file = tmp_path / "fa-01.yaml"
        task_file.write_text(yaml.dump(_sample_task_dict()))
        task = load(task_file)
        assert task.id == "FA-01"
        assert task.tier == 1

    def test_load_missing_file(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            load(tmp_path / "nonexistent.yaml")

    def test_load_invalid_schema(self, tmp_path: Path):
        bad = _sample_task_dict()
        del bad["id"]
        task_file = tmp_path / "bad.yaml"
        task_file.write_text(yaml.dump(bad))
        with pytest.raises(TaskValidationError, match="Validation error"):
            load(task_file)

    def test_load_all_detects_duplicates(self, tmp_path: Path):
        d = _sample_task_dict()
        (tmp_path / "a.yaml").write_text(yaml.dump(d))
        (tmp_path / "b.yaml").write_text(yaml.dump(d))  # Same ID
        with pytest.raises(TaskValidationError, match="Duplicate task ID"):
            load_all(tmp_path)

    def test_load_all_recursive(self, tmp_path: Path):
        sub = tmp_path / "tier1"
        sub.mkdir()
        d1 = _sample_task_dict()
        d2 = _sample_task_dict()
        d2["id"] = "FA-02"
        (sub / "fa-01.yaml").write_text(yaml.dump(d1))
        (sub / "fa-02.yaml").write_text(yaml.dump(d2))
        tasks = load_all(tmp_path)
        assert len(tasks) == 2
        assert {t.id for t in tasks} == {"FA-01", "FA-02"}


# ---------------------------------------------------------------------------
# Context injector tests
# ---------------------------------------------------------------------------


class _MockBackend:
    """Mock backend that returns canned data."""

    def __init__(self, data: dict[str, list[dict]]):
        self._data = data

    def query(self, view, *, filters=None, columns=None, limit=None):
        rows = self._data.get(view, [])
        if columns:
            rows = [{c: r.get(c) for c in columns} for r in rows]
        if limit:
            rows = rows[:limit]
        return rows

    def get_connection(self):
        return None

    def close(self):
        pass


class TestContextInjector:
    def test_simple_resolution(self):
        task = TaskDefinition(**_sample_task_dict())
        backend = _MockBackend({
            "fund_reported_info": [
                {"series_name": "Vanguard 500", "net_assets": 500000000000, "accession_no": "ACC-1"}
            ],
        })
        data = resolve_data(task, backend)
        assert "fund_reported_info" in data
        assert data["fund_reported_info"][0]["series_name"] == "Vanguard 500"

    def test_join_resolution(self):
        d = _sample_task_dict()
        d["data_requirements"].append(
            {"view": "investment_or_security", "filter": {"join": "fund_reported_info.accession_no"}, "columns": ["name", "value_usd"]}
        )
        task = TaskDefinition(**d)
        backend = _MockBackend({
            "fund_reported_info": [{"series_name": "Test", "net_assets": 1e9, "accession_no": "ACC-1"}],
            "investment_or_security": [{"name": "Apple", "value_usd": 1e6, "accession_no": "ACC-1"}],
        })
        data = resolve_data(task, backend)
        assert "investment_or_security" in data

    def test_min_filing_date_enforcement(self):
        task = TaskDefinition(**_sample_task_dict())
        data = {"fund_reported_info": [{"period_of_report": "2023-06-30", "series_name": "X"}]}
        with pytest.raises(ValueError, match="Anti-contamination"):
            enforce_min_filing_date(task, data)

    def test_min_filing_date_passes(self):
        task = TaskDefinition(**_sample_task_dict())
        data = {"fund_reported_info": [{"period_of_report": "2024-09-30", "series_name": "X"}]}
        enforce_min_filing_date(task, data)  # Should not raise


# ---------------------------------------------------------------------------
# Prompt renderer tests
# ---------------------------------------------------------------------------


class TestPromptRenderer:
    def test_basic_rendering(self):
        task = TaskDefinition(**_sample_task_dict())
        data = {"fund_reported_info": [{"series_name": "Vanguard 500", "net_assets": 500e9}]}
        prompt = render_prompt(task, data)
        # Synthetic alias should replace series_name
        assert "TestFund Equity" in prompt

    def test_data_json_helper(self):
        d = _sample_task_dict()
        d["task_prompt"] = "Data: {{ data_json('fund_reported_info') }}"
        task = TaskDefinition(**d)
        data = {"fund_reported_info": [{"x": 1}]}
        prompt = render_prompt(task, data)
        parsed = json.loads(prompt.replace("Data: ", ""))
        assert parsed == [{"x": 1}]
