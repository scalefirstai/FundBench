"""Integration tests for validate_task.py CLI script."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml


@pytest.fixture
def sample_task_yaml(tmp_path: Path) -> Path:
    """Create a valid sample task YAML for testing."""
    task = {
        "id": "TEST-01",
        "version": "1.0",
        "tier": 1,
        "domain": "test",
        "skill": "test_skill",
        "title": "Test Task",
        "human_time_minutes": 10,
        "data_requirements": [],
        "task_params": {},
        "task_prompt": "This is a test task with no data requirements.",
        "gold_answers": {
            "result": {
                "type": "scalar",
                "expected": 42.0,
                "tolerance_abs": 1.0,
            }
        },
        "evaluation": {
            "method": "rubric_decomposed",
            "max_score": 10,
            "rubrics": [
                {
                    "id": "r1",
                    "description": "Correct result",
                    "points": 10,
                    "auto_gradeable": True,
                    "checks": ["abs(result - 42.0) <= 1.0"],
                }
            ],
        },
        "anti_contamination": {
            "min_filing_date": "2024-01-01",
            "rotate_params_quarterly": False,
        },
    }
    yaml_path = tmp_path / "test-01.yaml"
    yaml_path.write_text(yaml.dump(task))
    return yaml_path


@pytest.fixture
def invalid_task_yaml(tmp_path: Path) -> Path:
    """Create an invalid task YAML (missing required fields)."""
    task = {
        "version": "1.0",
        "tier": 1,
        # Missing 'id', 'domain', 'skill', 'title', 'task_prompt', etc.
    }
    yaml_path = tmp_path / "bad.yaml"
    yaml_path.write_text(yaml.dump(task))
    return yaml_path


class TestValidateTaskCLI:
    def test_valid_task_exits_zero(self, sample_task_yaml: Path):
        """Valid task YAML should exit with code 0."""
        result = subprocess.run(
            [sys.executable, "scripts/validate_task.py", str(sample_task_yaml)],
            capture_output=True,
            text=True,
            cwd="/Volumes/D/Projects/FundBench",
            env={**__import__("os").environ, "PYTHONPATH": "/Volumes/D/Projects/FundBench"},
        )
        assert result.returncode == 0

    def test_invalid_task_exits_one(self, invalid_task_yaml: Path):
        """Invalid task YAML should exit with code 1 (schema error)."""
        result = subprocess.run(
            [sys.executable, "scripts/validate_task.py", str(invalid_task_yaml)],
            capture_output=True,
            text=True,
            cwd="/Volumes/D/Projects/FundBench",
            env={**__import__("os").environ, "PYTHONPATH": "/Volumes/D/Projects/FundBench"},
        )
        assert result.returncode == 1

    def test_missing_file_exits_one(self, tmp_path: Path):
        """Missing file should exit with code 1."""
        result = subprocess.run(
            [sys.executable, "scripts/validate_task.py", str(tmp_path / "nonexistent.yaml")],
            capture_output=True,
            text=True,
            cwd="/Volumes/D/Projects/FundBench",
            env={**__import__("os").environ, "PYTHONPATH": "/Volumes/D/Projects/FundBench"},
        )
        assert result.returncode == 1

    def test_verbose_flag(self, sample_task_yaml: Path):
        """Verbose flag should print rendered prompt."""
        result = subprocess.run(
            [sys.executable, "scripts/validate_task.py", str(sample_task_yaml), "--verbose"],
            capture_output=True,
            text=True,
            cwd="/Volumes/D/Projects/FundBench",
            env={**__import__("os").environ, "PYTHONPATH": "/Volumes/D/Projects/FundBench"},
        )
        assert result.returncode == 0
        assert "RENDERED PROMPT" in result.stdout
