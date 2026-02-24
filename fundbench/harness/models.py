"""Pydantic models for FundBench task YAML schema."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator


class ParameterResolutionError(Exception):
    """Raised when a ${PARAM} placeholder cannot be resolved."""


class TaskValidationError(Exception):
    """Raised when a task YAML fails schema validation."""


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------


class DataRequirement(BaseModel):
    """A logical data query declared by a task."""

    view: str
    filter: Dict[str, Any] = Field(default_factory=dict)
    columns: Optional[List[str]] = None
    limit: Optional[int] = None
    join: Optional[str] = None  # e.g. "fund_reported_info.accession_no"


class GoldAnswer(BaseModel):
    """Expected answer for one output of a task."""

    type: Literal["scalar", "boolean", "table", "set"]
    expected: Any = None
    tolerance_abs: Optional[float] = None
    tolerance_pct: Optional[float] = None
    row_count: Optional[int] = None
    expected_aggregate: Optional[float] = None
    columns: Optional[List[str]] = None


class RubricItem(BaseModel):
    """A single rubric item in the evaluation."""

    id: str
    description: str
    points: Union[int, float]
    auto_gradeable: bool = True
    checks: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class Evaluation(BaseModel):
    """Evaluation configuration for a task."""

    method: str = "rubric_decomposed"
    max_score: Union[int, float] = 10
    rubrics: List[RubricItem] = Field(default_factory=list)


class AntiContamination(BaseModel):
    """Anti-contamination metadata for a task."""

    min_filing_date: Optional[str] = None
    rotate_params_quarterly: bool = False
    synthetic_fund_alias: Optional[str] = None


# ---------------------------------------------------------------------------
# Top-level TaskDefinition
# ---------------------------------------------------------------------------


class TaskDefinition(BaseModel):
    """Full schema for a FundBench task YAML file."""

    id: str
    version: str = "1.0"
    tier: Literal[1, 2, 3]
    domain: str
    skill: str
    title: str
    human_time_minutes: Union[int, float]
    human_validator: Optional[str] = None

    data_requirements: List[DataRequirement] = Field(default_factory=list)
    task_params: Dict[str, Any] = Field(default_factory=dict)
    task_prompt: str

    gold_answers: Dict[str, GoldAnswer] = Field(default_factory=dict)
    evaluation: Evaluation = Field(default_factory=Evaluation)
    anti_contamination: AntiContamination = Field(default_factory=AntiContamination)

    @model_validator(mode="after")
    def validate_rubric_points(self) -> "TaskDefinition":
        total = sum(r.points for r in self.evaluation.rubrics)
        if self.evaluation.rubrics and total != self.evaluation.max_score:
            raise ValueError(
                f"Rubric points sum to {total}, expected max_score={self.evaluation.max_score}"
            )
        return self


# ---------------------------------------------------------------------------
# Parameter resolution
# ---------------------------------------------------------------------------

_PARAM_RE = re.compile(r"\$\{(\w+)\}")


def resolve_params(value: Any, params: Dict[str, Any]) -> Any:
    """Recursively resolve ``${PARAM_NAME}`` placeholders in *value*.

    Raises ``ParameterResolutionError`` for undefined parameters.
    """
    if isinstance(value, str):
        def _replace(m: re.Match) -> str:
            name = m.group(1)
            if name not in params:
                raise ParameterResolutionError(
                    f"Undefined parameter '${{{name}}}' — available: {sorted(params.keys())}"
                )
            return str(params[name])
        return _PARAM_RE.sub(_replace, value)
    if isinstance(value, dict):
        return {k: resolve_params(v, params) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve_params(v, params) for v in value]
    return value


def resolve_task_filters(task: TaskDefinition) -> list:
    """Resolve all data_requirement filters for *task*, returning resolved filter dicts."""
    resolved = []
    for req in task.data_requirements:
        resolved.append(resolve_params(req.filter, task.task_params))
    return resolved
