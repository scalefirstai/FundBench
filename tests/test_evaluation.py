"""Tests for evaluation graders, output parser, and leaderboard."""

from __future__ import annotations

import pytest

from fundbench.harness.evaluator import (
    EvaluationResult,
    evaluate_task,
    grade_exact_match,
    grade_set_precision_recall,
    grade_table_aggregate,
    grade_tolerance_abs,
    grade_tolerance_rel,
)
from fundbench.harness.output_parser import (
    extract_boolean,
    extract_scalar,
    extract_set,
    extract_table,
)
from fundbench.harness.leaderboard import compute_leaderboard
from fundbench.harness.models import (
    Evaluation,
    GoldAnswer,
    RubricItem,
    TaskDefinition,
)
from fundbench.harness.runner import TaskResult
from fundbench.agents.base_agent import TokenUsage


# ---------------------------------------------------------------------------
# Output parser tests
# ---------------------------------------------------------------------------


class TestExtractScalar:
    def test_dollar_amount(self):
        v = extract_scalar("The total management fee for the month is $847,320.55")
        assert v == pytest.approx(847320.55)

    def test_with_key(self):
        v = extract_scalar("NAV delta: 49,500.00 dollars", key="NAV delta")
        assert v == pytest.approx(49500.0)

    def test_negative(self):
        v = extract_scalar("The loss was -1234.56")
        assert v == pytest.approx(1234.56)  # absolute value captured

    def test_no_number(self):
        assert extract_scalar("no numbers here") is None


class TestExtractBoolean:
    def test_true(self):
        assert extract_boolean("The answer is true") is True

    def test_false(self):
        assert extract_boolean("Result: false") is False

    def test_key_match(self):
        assert extract_boolean("tier_breakpoints_applied: yes", "tier_breakpoints_applied") is True

    def test_no_boolean(self):
        assert extract_boolean("1234 5678") is None


class TestExtractTable:
    def test_markdown_table(self):
        text = """\
| date | amount |
|------|--------|
| 2024-01-01 | 100 |
| 2024-01-02 | 200 |
"""
        rows = extract_table(text)
        assert len(rows) == 2
        assert rows[0]["date"] == "2024-01-01"
        assert rows[1]["amount"] == 200

    def test_json_array(self):
        text = 'Here is the data: [{"x": 1}, {"x": 2}]'
        rows = extract_table(text)
        assert len(rows) == 2

    def test_no_table(self):
        assert extract_table("just some text") == []


class TestExtractSet:
    def test_cusip_patterns(self):
        text = "Breaks found: 037833100, 594918104, BADCUSIP9"
        items = extract_set(text)
        assert "037833100" in items
        assert "594918104" in items

    def test_bulleted_list(self):
        text = "Identified breaks:\n- Quantity mismatch\n- Price difference\n- Missing position"
        items = extract_set(text)
        assert "Quantity mismatch" in items
        assert "Price difference" in items


# ---------------------------------------------------------------------------
# Grader tests
# ---------------------------------------------------------------------------


class TestGradeExactMatch:
    def test_match(self):
        assert grade_exact_match("037833100", "037833100") is True

    def test_case_insensitive(self):
        assert grade_exact_match("True", "true") is True

    def test_whitespace_trimmed(self):
        assert grade_exact_match("  hello ", "hello") is True

    def test_mismatch(self):
        assert grade_exact_match("foo", "bar") is False


class TestGradeToleranceAbs:
    def test_within(self):
        assert grade_tolerance_abs(847380.00, 847320.55, 100.0) is True

    def test_outside(self):
        assert grade_tolerance_abs(848000.00, 847320.55, 100.0) is False

    def test_exact(self):
        assert grade_tolerance_abs(100.0, 100.0, 0.0) is True


class TestGradeToleranceRel:
    def test_within(self):
        assert grade_tolerance_rel(0.0524, 0.0523, 0.01) is True

    def test_outside(self):
        assert grade_tolerance_rel(0.06, 0.0523, 0.01) is False

    def test_gold_zero(self):
        assert grade_tolerance_rel(0.0, 0.0, 0.01) is True
        assert grade_tolerance_rel(0.001, 0.0, 0.01) is False


class TestGradeTableAggregate:
    def test_correct(self):
        rows = [{"val": 100}, {"val": 200}]
        passed, _ = grade_table_aggregate(
            rows, expected_row_count=2, expected_aggregate=300.0,
            aggregate_column="val", tolerance_pct=0.01,
        )
        assert passed is True

    def test_wrong_row_count(self):
        rows = [{"val": 100}]
        passed, detail = grade_table_aggregate(
            rows, expected_row_count=2, expected_aggregate=100.0,
            aggregate_column="val",
        )
        assert passed is False
        assert "row_count" in detail


class TestGradeSetPrecisionRecall:
    def test_perfect(self):
        p, r = grade_set_precision_recall({"a", "b", "c"}, {"a", "b", "c"})
        assert p == 1.0
        assert r == 1.0

    def test_partial(self):
        p, r = grade_set_precision_recall({"a", "b", "x"}, {"a", "b", "c"})
        assert p == pytest.approx(2 / 3)
        assert r == pytest.approx(2 / 3)

    def test_empty_result(self):
        p, r = grade_set_precision_recall(set(), {"a", "b"})
        assert p == 0.0
        assert r == 0.0


# ---------------------------------------------------------------------------
# Evaluator integration test
# ---------------------------------------------------------------------------


class TestEvaluateTask:
    def _make_task(self) -> TaskDefinition:
        return TaskDefinition(
            id="T-01",
            tier=1,
            domain="test",
            skill="test",
            title="Test",
            human_time_minutes=10,
            task_prompt="test",
            gold_answers={
                "total_fee": GoldAnswer(type="scalar", expected=847320.55, tolerance_abs=100),
                "applied": GoldAnswer(type="boolean", expected=True),
            },
            evaluation=Evaluation(
                max_score=6,
                rubrics=[
                    RubricItem(id="r1", description="Fee total", points=3, checks=["abs(total_fee - 847320.55) <= 100"]),
                    RubricItem(id="r2", description="Applied flag", points=3, checks=["applied == true"]),
                ],
            ),
        )

    def test_full_pass(self):
        task = self._make_task()
        output = "The total fee is $847,350.00 and tier_breakpoints were applied: true"
        result = evaluate_task(task, output)
        assert result.total_score == 6
        assert all(r.passed for r in result.rubric_results)

    def test_partial_pass(self):
        task = self._make_task()
        output = "The total fee is $900,000.00 but applied: true"
        result = evaluate_task(task, output)
        assert result.total_score == 3  # Only r2 passes


# ---------------------------------------------------------------------------
# Leaderboard test
# ---------------------------------------------------------------------------


class TestLeaderboard:
    def test_compute(self):
        tasks = [
            TaskDefinition(
                id="T1", tier=1, domain="fa", skill="s", title="T",
                human_time_minutes=15, task_prompt="p",
                evaluation=Evaluation(max_score=10, rubrics=[]),
            ),
            TaskDefinition(
                id="T2", tier=2, domain="rec", skill="s", title="T",
                human_time_minutes=45, task_prompt="p",
                evaluation=Evaluation(max_score=10, rubrics=[]),
            ),
        ]
        evals = [
            EvaluationResult(task_id="T1", total_score=8, max_score=10),
            EvaluationResult(task_id="T2", total_score=5, max_score=10),
        ]
        results = [
            TaskResult(task_id="T1", status="success", usage=TokenUsage(100, 50)),
            TaskResult(task_id="T2", status="success", usage=TokenUsage(200, 100)),
        ]
        lb = compute_leaderboard(tasks, evals, results)
        assert "overall_score" in lb
        assert "domain_scores" in lb
        assert "tier_pass_rates" in lb
        assert "cost_per_task_usd" in lb
        assert lb["overall_score"] > 0
