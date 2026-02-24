"""Tests for Pydantic task models and parameter resolution."""

from __future__ import annotations

import pytest

from fundbench.harness.models import (
    AntiContamination,
    DataRequirement,
    Evaluation,
    GoldAnswer,
    ParameterResolutionError,
    RubricItem,
    TaskDefinition,
    resolve_params,
    resolve_task_filters,
)


# ---------------------------------------------------------------------------
# TaskDefinition round-trip
# ---------------------------------------------------------------------------


class TestTaskDefinition:
    def _make_task(self, **overrides) -> TaskDefinition:
        base = dict(
            id="FA-01",
            tier=1,
            domain="fund_accounting",
            skill="nav_cross_verification",
            title="NAV Cross-Verification",
            human_time_minutes=15,
            task_prompt="Verify the NAV for {{ series_name }}.",
            gold_answers={
                "nav_delta": GoldAnswer(type="scalar", expected=50000.0, tolerance_abs=100.0)
            },
            evaluation=Evaluation(
                method="rubric_decomposed",
                max_score=10,
                rubrics=[
                    RubricItem(id="r1", description="Position summation", points=3, checks=["nav_delta <= 100"]),
                    RubricItem(id="r2", description="Delta computation", points=3, checks=[]),
                    RubricItem(id="r3", description="Classification", points=4, auto_gradeable=False),
                ],
            ),
        )
        base.update(overrides)
        return TaskDefinition(**base)

    def test_valid_task_round_trip(self):
        task = self._make_task()
        assert task.id == "FA-01"
        assert task.tier == 1
        assert len(task.evaluation.rubrics) == 3

    def test_rubric_points_must_sum_to_max(self):
        with pytest.raises(ValueError, match="Rubric points sum"):
            self._make_task(
                evaluation=Evaluation(
                    max_score=10,
                    rubrics=[
                        RubricItem(id="r1", description="a", points=5),
                        RubricItem(id="r2", description="b", points=3),
                    ],
                ),
            )

    def test_invalid_tier_rejected(self):
        with pytest.raises(Exception):
            self._make_task(tier=4)

    def test_gold_answer_types(self):
        task = self._make_task(
            gold_answers={
                "a": GoldAnswer(type="scalar", expected=1.0, tolerance_abs=0.01),
                "b": GoldAnswer(type="boolean", expected=True),
                "c": GoldAnswer(type="table", row_count=10, expected_aggregate=500.0),
                "d": GoldAnswer(type="set", expected=["CUSIP1", "CUSIP2"]),
            }
        )
        assert task.gold_answers["a"].type == "scalar"
        assert task.gold_answers["b"].expected is True
        assert task.gold_answers["c"].row_count == 10
        assert task.gold_answers["d"].type == "set"


# ---------------------------------------------------------------------------
# Parameter resolution
# ---------------------------------------------------------------------------


class TestParameterResolution:
    def test_simple_string_param(self):
        result = resolve_params("${FUND_ID}", {"FUND_ID": "S000002848"})
        assert result == "S000002848"

    def test_param_in_dict(self):
        result = resolve_params(
            {"series_id": "${SID}", "period": "${P}"},
            {"SID": "S000025654", "P": "2024-09-30"},
        )
        assert result == {"series_id": "S000025654", "period": "2024-09-30"}

    def test_param_in_list(self):
        result = resolve_params(["${A}", "${B}"], {"A": "x", "B": "y"})
        assert result == ["x", "y"]

    def test_nested_dict(self):
        result = resolve_params(
            {"filter": {"gte": "${START}", "lte": "${END}"}},
            {"START": "2024-01-01", "END": "2024-12-31"},
        )
        assert result == {"filter": {"gte": "2024-01-01", "lte": "2024-12-31"}}

    def test_missing_param_raises(self):
        with pytest.raises(ParameterResolutionError, match="UNDEFINED"):
            resolve_params("${UNDEFINED}", {})

    def test_non_string_passthrough(self):
        assert resolve_params(42, {}) == 42
        assert resolve_params(None, {}) is None

    def test_resolve_task_filters(self):
        task = TaskDefinition(
            id="T-01",
            tier=1,
            domain="test",
            skill="test",
            title="Test",
            human_time_minutes=5,
            task_prompt="Test.",
            data_requirements=[
                DataRequirement(
                    view="fund_reported_info",
                    filter={"series_id": "${SID}", "period_of_report": {"gte": "${START}"}},
                )
            ],
            task_params={"SID": "S000002848", "START": "2024-01-01"},
        )
        resolved = resolve_task_filters(task)
        assert resolved == [{"series_id": "S000002848", "period_of_report": {"gte": "2024-01-01"}}]


# ---------------------------------------------------------------------------
# Sub-model tests
# ---------------------------------------------------------------------------


class TestDataRequirement:
    def test_defaults(self):
        dr = DataRequirement(view="fx_rates")
        assert dr.filter == {}
        assert dr.columns is None
        assert dr.limit is None


class TestAntiContamination:
    def test_defaults(self):
        ac = AntiContamination()
        assert ac.rotate_params_quarterly is False
        assert ac.synthetic_fund_alias is None
