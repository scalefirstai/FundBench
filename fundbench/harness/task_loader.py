"""Task loader — load and validate task YAML files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from fundbench.harness.models import TaskDefinition, TaskValidationError


def load(path: str | Path) -> TaskDefinition:
    """Load a single task YAML file and return a validated TaskDefinition.

    Raises ``TaskValidationError`` on schema violations.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Task file not found: {path}")

    with open(path) as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise TaskValidationError(f"Task file {path} is not a YAML mapping")

    try:
        return TaskDefinition(**raw)
    except ValidationError as e:
        raise TaskValidationError(f"Validation error in {path}: {e}") from e


def load_all(directory: str | Path) -> list[TaskDefinition]:
    """Recursively load all task YAML files in *directory*.

    Raises ``TaskValidationError`` on duplicate task IDs.
    """
    directory = Path(directory)
    if not directory.is_dir():
        raise FileNotFoundError(f"Task directory not found: {directory}")

    tasks: list[TaskDefinition] = []
    seen_ids: dict[str, Path] = {}

    for yaml_path in sorted(directory.rglob("*.yaml")):
        task = load(yaml_path)
        if task.id in seen_ids:
            raise TaskValidationError(
                f"Duplicate task ID '{task.id}' in {yaml_path} "
                f"(first seen in {seen_ids[task.id]})"
            )
        seen_ids[task.id] = yaml_path
        tasks.append(task)

    return tasks
