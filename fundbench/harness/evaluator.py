"""Evaluator — rubric-decomposed scoring engine for FundBench tasks."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from fundbench.harness.models import GoldAnswer, RubricItem, TaskDefinition
from fundbench.harness.output_parser import (
    extract_boolean,
    extract_scalar,
    extract_set,
    extract_table,
)

logger = logging.getLogger(__name__)


@dataclass
class RubricResult:
    """Result of evaluating a single rubric item."""

    rubric_id: str
    description: str
    max_points: float
    awarded_points: float
    passed: bool
    details: str = ""


@dataclass
class EvaluationResult:
    """Full evaluation result for a task."""

    task_id: str
    total_score: float
    max_score: float
    rubric_results: list[RubricResult] = field(default_factory=list)
    needs_judge: list[str] = field(default_factory=list)  # rubric IDs needing LLM judge


def evaluate_task(
    task: TaskDefinition,
    agent_output: str,
    *,
    judge_fn: Any | None = None,
) -> EvaluationResult:
    """Evaluate agent output against task rubrics.

    For auto-gradeable items, runs check expressions against extracted output.
    For non-auto-gradeable items, delegates to *judge_fn* if provided,
    otherwise marks as needing review.
    """
    extracted = _extract_all(task, agent_output)
    result = EvaluationResult(
        task_id=task.id,
        total_score=0,
        max_score=task.evaluation.max_score,
    )

    for rubric in task.evaluation.rubrics:
        if rubric.auto_gradeable:
            rr = _evaluate_auto(rubric, extracted, task.gold_answers)
        elif judge_fn is not None:
            rr = judge_fn(rubric, agent_output)
        else:
            rr = RubricResult(
                rubric_id=rubric.id,
                description=rubric.description,
                max_points=rubric.points,
                awarded_points=0,
                passed=False,
                details="Needs LLM-as-judge or human review",
            )
            result.needs_judge.append(rubric.id)

        result.rubric_results.append(rr)
        result.total_score += rr.awarded_points

    return result


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------


def _extract_all(
    task: TaskDefinition,
    agent_output: str,
) -> dict[str, Any]:
    """Extract structured values from agent output based on gold answer types."""
    extracted: dict[str, Any] = {}

    for key, gold in task.gold_answers.items():
        if gold.type == "scalar":
            extracted[key] = extract_scalar(agent_output, key)
        elif gold.type == "boolean":
            extracted[key] = extract_boolean(agent_output, key)
        elif gold.type == "table":
            extracted[key] = extract_table(agent_output)
        elif gold.type == "set":
            extracted[key] = extract_set(agent_output)

    return extracted


# ---------------------------------------------------------------------------
# Auto-grading
# ---------------------------------------------------------------------------


def _evaluate_auto(
    rubric: RubricItem,
    extracted: dict[str, Any],
    gold_answers: dict[str, GoldAnswer],
) -> RubricResult:
    """Evaluate an auto-gradeable rubric item."""
    all_passed = True
    details_parts: list[str] = []

    for check_expr in rubric.checks:
        passed, detail = _evaluate_check(check_expr, extracted, gold_answers)
        if not passed:
            all_passed = False
        details_parts.append(detail)

    if not rubric.checks:
        # No checks defined — pass by default (shouldn't happen, but handle gracefully)
        all_passed = True
        details_parts.append("No checks defined")

    return RubricResult(
        rubric_id=rubric.id,
        description=rubric.description,
        max_points=rubric.points,
        awarded_points=rubric.points if all_passed else 0,
        passed=all_passed,
        details="; ".join(details_parts),
    )


def _evaluate_check(
    expr: str,
    extracted: dict[str, Any],
    gold_answers: dict[str, GoldAnswer],
) -> tuple[bool, str]:
    """Evaluate a single check expression.

    Supports patterns like:
    - ``abs(month_end_total_fee - 847320.55) <= 100``
    - ``daily_accrual_schedule.row_count == 31``
    - ``tier_breakpoints_applied == true``
    """
    try:
        # Handle .row_count accessor
        row_count_match = re.match(r"(\w+)\.row_count\s*(==|>=|<=)\s*(\d+)", expr)
        if row_count_match:
            key, op, expected = row_count_match.groups()
            table = extracted.get(key, [])
            actual = len(table) if isinstance(table, list) else 0
            return _compare(actual, op, int(expected)), f"{key}.row_count={actual} {op} {expected}"

        # Handle abs(x - y) <= tol
        abs_match = re.match(r"abs\((\w+)\s*-\s*([\d.]+)\)\s*<=\s*([\d.]+)", expr)
        if abs_match:
            key, gold_val, tol = abs_match.groups()
            actual = extracted.get(key)
            if actual is None:
                return False, f"{key}: not extracted from output"
            delta = abs(float(actual) - float(gold_val))
            passed = delta <= float(tol)
            return passed, f"abs({actual} - {gold_val}) = {delta:.4f} <= {tol}: {passed}"

        # Handle simple comparison: key == value
        simple_match = re.match(r"(\w+)\s*(==|!=|>=|<=|>|<)\s*(.+)", expr)
        if simple_match:
            key, op, expected_str = simple_match.groups()
            actual = extracted.get(key)
            expected = _parse_check_value(expected_str.strip())
            if actual is None:
                return False, f"{key}: not extracted from output"
            return _compare(actual, op, expected), f"{key}={actual} {op} {expected}"

        return False, f"Unrecognized check expression: {expr}"

    except Exception as e:
        return False, f"Error evaluating '{expr}': {e}"


def _compare(actual: Any, op: str, expected: Any) -> bool:
    """Compare two values using the given operator."""
    if op == "==":
        return actual == expected
    if op == "!=":
        return actual != expected
    if op == ">=":
        return actual >= expected
    if op == "<=":
        return actual <= expected
    if op == ">":
        return actual > expected
    if op == "<":
        return actual < expected
    return False


def _parse_check_value(s: str) -> Any:
    """Parse a value from a check expression."""
    s = s.strip().strip("'\"")
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


# ---------------------------------------------------------------------------
# Grader functions (used by evaluator and tests)
# ---------------------------------------------------------------------------


def grade_exact_match(result: str, gold: str) -> bool:
    """Case-insensitive, whitespace-trimmed exact match."""
    return result.strip().lower() == gold.strip().lower()


def grade_tolerance_abs(result: float, gold: float, tolerance: float) -> bool:
    """Absolute tolerance: |result - gold| <= tolerance."""
    return abs(result - gold) <= tolerance


def grade_tolerance_rel(result: float, gold: float, tolerance_pct: float) -> bool:
    """Relative tolerance: |result - gold| / |gold| <= tolerance_pct."""
    if gold == 0:
        return result == 0
    return abs(result - gold) / abs(gold) <= tolerance_pct


def grade_table_aggregate(
    rows: list[dict[str, Any]],
    *,
    expected_row_count: int | None = None,
    expected_aggregate: float | None = None,
    aggregate_column: str | None = None,
    tolerance_pct: float = 0.01,
) -> tuple[bool, str]:
    """Grade a table by row count and aggregate."""
    issues: list[str] = []

    if expected_row_count is not None and len(rows) != expected_row_count:
        issues.append(f"row_count: {len(rows)} != {expected_row_count}")

    if expected_aggregate is not None and aggregate_column:
        total = sum(float(r.get(aggregate_column, 0)) for r in rows)
        if expected_aggregate != 0:
            rel_err = abs(total - expected_aggregate) / abs(expected_aggregate)
        else:
            rel_err = abs(total)
        if rel_err > tolerance_pct:
            issues.append(
                f"aggregate({aggregate_column})={total:.4f}, "
                f"expected={expected_aggregate:.4f}, "
                f"rel_err={rel_err:.6f} > {tolerance_pct}"
            )

    return len(issues) == 0, "; ".join(issues) if issues else "OK"


def grade_set_precision_recall(
    result_set: set[str],
    gold_set: set[str],
) -> tuple[float, float]:
    """Compute precision and recall of result_set against gold_set."""
    if not result_set:
        return (0.0, 0.0)
    tp = len(result_set & gold_set)
    precision = tp / len(result_set)
    recall = tp / len(gold_set) if gold_set else 0.0
    return precision, recall
